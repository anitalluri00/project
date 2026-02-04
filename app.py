import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import time
import os
from dotenv import load_dotenv

# Import custom modules
from utils.router_connector import RouterConnector
from utils.network_scanner import NetworkScanner
from utils.data_processor import DataProcessor

# Page configuration
st.set_page_config(
    page_title="Network Monitoring Dashboard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load environment variables
load_dotenv()

class NetworkMonitorApp:
    def __init__(self):
        self.data_processor = DataProcessor()
        self.network_scanner = NetworkScanner()
        self.router_connections = {}
        self.init_session_state()
        self.init_router_connections()

    def init_session_state(self):
        """Initialize persistent session state defaults"""
        defaults = {
            "monitoring_active": False,
            "refresh_interval": 60,
            "analysis_hours": 24,
            "network_range": "192.168.0.0/24",
            "last_scan_at": None
        }
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value
        
    def init_router_connections(self):
        """Initialize router connections from environment variables"""
        try:
            # Router 1
            router1_url = os.getenv('ROUTER1_URL')
            router1_user = os.getenv('ROUTER1_USERNAME')
            router1_pass = os.getenv('ROUTER1_PASSWORD')
            
            if router1_url and router1_user and router1_pass:
                self.router_connections['Router1'] = RouterConnector(
                    router1_url, router1_user, router1_pass
                )
            
            # Router 2
            router2_url = os.getenv('ROUTER2_URL')
            router2_user = os.getenv('ROUTER2_USERNAME')
            router2_pass = os.getenv('ROUTER2_PASSWORD')
            
            if router2_url and router2_user and router2_pass:
                self.router_connections['Router2'] = RouterConnector(
                    router2_url, router2_user, router2_pass
                )
                
        except Exception as e:
            st.error(f"Error initializing router connections: {e}")
    
    def sidebar(self):
        """Create sidebar controls"""
        with st.sidebar:
            st.title("📡 Network Monitor")
            st.markdown("---")
            
            # Monitoring controls
            st.subheader("Monitoring Controls")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("▶️ Start Monitoring", type="primary"):
                    self.start_monitoring()
            with col2:
                if st.button("⏹️ Stop Monitoring"):
                    self.stop_monitoring()
            
            st.markdown("---")
            
            # Router connections
            st.subheader("Router Status")
            for router_name, router_conn in self.router_connections.items():
                if st.button(f"Connect to {router_name}"):
                    with st.spinner(f"Connecting to {router_name}..."):
                        if router_conn.connect():
                            st.success(f"Connected to {router_name}")
                        else:
                            st.error(f"Failed to connect to {router_name}")
            
            st.markdown("---")
            
            # Data analysis options
            st.subheader("Analysis Options")
            self.analysis_hours = st.slider(
                "Analysis Period (hours)",
                min_value=1,
                max_value=168,
                value=st.session_state.analysis_hours,
                key="analysis_hours"
            )
            
            # Refresh interval
            self.refresh_interval = st.select_slider(
                "Refresh Interval (seconds)",
                options=[10, 30, 60, 300, 600],
                value=st.session_state.refresh_interval,
                key="refresh_interval"
            )
            
            st.markdown("---")
            
            # Export data
            if st.button("📥 Export Data"):
                self.export_data()
            
            st.markdown("---")
            st.info("""
            **Features:**
            - Real-time device monitoring
            - Bandwidth usage analysis
            - Anomaly detection
            - Connection pattern analysis
            - Predictive analytics
            """)
    
    def dashboard_header(self):
        """Create dashboard header"""
        col1, col2, col3, col4 = st.columns(4)
        
        # Total devices
        devices_df = self.data_processor.get_device_statistics()
        total_devices = len(devices_df) if not devices_df.empty else 0
        
        with col1:
            st.metric(
                label="Total Devices",
                value=total_devices,
                delta="Online"
            )
        
        # Bandwidth usage
        bandwidth_df = self.data_processor.get_bandwidth_trend(hours=1)
        if not bandwidth_df.empty:
            current_upload = bandwidth_df['upload_rate'].iloc[-1]
            current_download = bandwidth_df['download_rate'].iloc[-1]
        else:
            current_upload = 0
            current_download = 0
        
        with col2:
            st.metric(
                label="Upload Speed",
                value=f"{current_upload:.1f} Mbps",
                delta="Current"
            )
        
        with col3:
            st.metric(
                label="Download Speed",
                value=f"{current_download:.1f} Mbps",
                delta="Current"
            )
        
        # Anomalies
        anomalies = self.data_processor.detect_anomalies()
        with col4:
            st.metric(
                label="Active Alerts",
                value=len(anomalies),
                delta="Issues" if anomalies else "Normal"
            )
    
    def device_monitoring_tab(self):
        """Device monitoring tab"""
        st.subheader("📱 Connected Devices")
        
        # Refresh button
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("🔄 Refresh Devices"):
                self.scan_devices()
        
        # Display devices
        devices_df = self.data_processor.get_device_statistics()
        
        if not devices_df.empty:
            # Show detailed table
            st.dataframe(
                devices_df.sort_values('avg_download', ascending=False),
                use_container_width=True
            )
            
            # Device distribution
            col1, col2 = st.columns(2)
            
            with col1:
                # Device type distribution
                device_counts = devices_df['device_type'].value_counts()
                fig = px.pie(
                    values=device_counts.values,
                    names=device_counts.index,
                    title="Device Type Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Connection type distribution
                if 'connection_type' in devices_df.columns:
                    conn_counts = devices_df['connection_type'].value_counts()
                    fig = px.bar(
                        x=conn_counts.index,
                        y=conn_counts.values,
                        title="Connection Type Distribution",
                        labels={'x': 'Connection Type', 'y': 'Count'}
                    )
                    st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No device data available. Start monitoring to collect data.")
    
    def bandwidth_analysis_tab(self):
        """Bandwidth analysis tab"""
        st.subheader("📊 Bandwidth Analysis")
        
        bandwidth_df = self.data_processor.get_bandwidth_trend(hours=self.analysis_hours)
        
        if not bandwidth_df.empty:
            # Create time series chart
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=bandwidth_df['timestamp'],
                y=bandwidth_df['download_rate'],
                name='Download Speed',
                line=dict(color='green', width=2)
            ))
            
            fig.add_trace(go.Scatter(
                x=bandwidth_df['timestamp'],
                y=bandwidth_df['upload_rate'],
                name='Upload Speed',
                line=dict(color='red', width=2)
            ))
            
            fig.update_layout(
                title="Bandwidth Usage Over Time",
                xaxis_title="Time",
                yaxis_title="Speed (Mbps)",
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Statistics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                avg_download = bandwidth_df['download_rate'].mean()
                st.metric("Avg Download", f"{avg_download:.1f} Mbps")
            
            with col2:
                max_download = bandwidth_df['download_rate'].max()
                st.metric("Max Download", f"{max_download:.1f} Mbps")
            
            with col3:
                avg_upload = bandwidth_df['upload_rate'].mean()
                st.metric("Avg Upload", f"{avg_upload:.1f} Mbps")
            
            with col4:
                max_upload = bandwidth_df['upload_rate'].max()
                st.metric("Max Upload", f"{max_upload:.1f} Mbps")
            
            # Bandwidth heatmap by hour
            bandwidth_df['hour'] = pd.to_datetime(bandwidth_df['timestamp']).dt.hour
            hourly_avg = bandwidth_df.groupby('hour').agg({
                'download_rate': 'mean',
                'upload_rate': 'mean'
            }).reset_index()
            
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(
                x=hourly_avg['hour'],
                y=hourly_avg['download_rate'],
                name='Download',
                marker_color='green'
            ))
            fig2.add_trace(go.Bar(
                x=hourly_avg['hour'],
                y=hourly_avg['upload_rate'],
                name='Upload',
                marker_color='red'
            ))
            
            fig2.update_layout(
                title="Average Bandwidth by Hour",
                xaxis_title="Hour of Day",
                yaxis_title="Speed (Mbps)",
                barmode='group'
            )
            
            st.plotly_chart(fig2, use_container_width=True)
            
        else:
            st.info("No bandwidth data available. Start monitoring to collect data.")
    
    def anomaly_detection_tab(self):
        """Anomaly detection and alerts tab"""
        st.subheader("🚨 Anomaly Detection")
        
        anomalies = self.data_processor.detect_anomalies()
        
        if anomalies:
            anomalies_df = pd.DataFrame(anomalies)
            
            # Display alerts
            for idx, anomaly in anomalies_df.iterrows():
                col1, col2, col3 = st.columns([1, 3, 1])
                
                with col1:
                    if anomaly['severity'] == 'High':
                        st.error("🔴 HIGH")
                    elif anomaly['severity'] == 'Medium':
                        st.warning("🟡 MEDIUM")
                    else:
                        st.info("🔵 LOW")
                
                with col2:
                    st.write(f"**{anomaly['type']}**")
                    st.write(f"Device: {anomaly['device']}")
                    st.write(f"Value: {anomaly['value']}")
                
                with col3:
                    st.write(f"Time: {anomaly['timestamp']}")
                
                st.markdown("---")
            
            # Anomaly statistics
            st.subheader("Anomaly Statistics")
            
            col1, col2 = st.columns(2)
            
            with col1:
                anomaly_types = anomalies_df['type'].value_counts()
                fig = px.pie(
                    values=anomaly_types.values,
                    names=anomaly_types.index,
                    title="Anomaly Types Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                severity_counts = anomalies_df['severity'].value_counts()
                fig = px.bar(
                    x=severity_counts.index,
                    y=severity_counts.values,
                    title="Severity Distribution",
                    color=severity_counts.index,
                    color_discrete_map={
                        'High': 'red',
                        'Medium': 'orange',
                        'Low': 'blue'
                    }
                )
                st.plotly_chart(fig, use_container_width=True)
        
        else:
            st.success("✅ No anomalies detected. Network is operating normally.")
    
    def predictive_analytics_tab(self):
        """Predictive analytics tab"""
        st.subheader("🔮 Predictive Analytics")
        
        # Load historical data
        devices_df = self.data_processor.get_device_statistics()
        bandwidth_df = self.data_processor.get_bandwidth_trend(hours=48)
        
        if not bandwidth_df.empty and len(bandwidth_df) > 10:
            bandwidth_df = bandwidth_df.copy()
            # Simple prediction using moving average
            bandwidth_df['download_ma'] = bandwidth_df['download_rate'].rolling(window=6).mean()
            bandwidth_df['upload_ma'] = bandwidth_df['upload_rate'].rolling(window=6).mean()
            
            # Predict next hour (simple extrapolation)
            last_download = bandwidth_df['download_rate'].iloc[-6:].mean()
            last_upload = bandwidth_df['upload_rate'].iloc[-6:].mean()
            
            # Display predictions
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    label="Predicted Download (next hour)",
                    value=f"{last_download:.1f} Mbps",
                    delta=f"{(last_download - bandwidth_df['download_rate'].mean()):.1f}"
                )
            
            with col2:
                st.metric(
                    label="Predicted Upload (next hour)",
                    value=f"{last_upload:.1f} Mbps",
                    delta=f"{(last_upload - bandwidth_df['upload_rate'].mean()):.1f}"
                )
            
            # Load prediction visualization
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=bandwidth_df['timestamp'],
                y=bandwidth_df['download_rate'],
                name='Actual Download',
                line=dict(color='lightgreen', width=1)
            ))
            
            fig.add_trace(go.Scatter(
                x=bandwidth_df['timestamp'],
                y=bandwidth_df['download_ma'],
                name='Download Trend',
                line=dict(color='darkgreen', width=3)
            ))
            
            # Add prediction point
            last_time = bandwidth_df['timestamp'].iloc[-1]
            pred_time = last_time + timedelta(hours=1)
            
            fig.add_trace(go.Scatter(
                x=[pred_time],
                y=[last_download],
                name='Predicted Download',
                mode='markers',
                marker=dict(size=12, color='red')
            ))
            
            fig.update_layout(
                title="Bandwidth Prediction",
                xaxis_title="Time",
                yaxis_title="Speed (Mbps)"
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Peak hour prediction
            bandwidth_df['hour'] = pd.to_datetime(bandwidth_df['timestamp']).dt.hour
            peak_hours = bandwidth_df.groupby('hour')['download_rate'].mean()
            predicted_peak = peak_hours.idxmax()
            
            st.info(f"**Predicted Peak Hour:** {predicted_peak}:00 - {predicted_peak+1}:00")
        
        else:
            st.info("Collect more data for accurate predictions (minimum 10 data points required).")
        
        # Device growth prediction
        if not devices_df.empty:
            st.subheader("Device Growth Analysis")
            
            # Simple linear growth prediction
            unique_devices = len(devices_df)
            days_data = min(30, unique_devices)  # Assume up to 30 days
            
            predicted_growth = unique_devices * 1.05  # 5% growth
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    label="Current Unique Devices",
                    value=unique_devices
                )
            
            with col2:
                st.metric(
                    label="Predicted (next month)",
                    value=f"{predicted_growth:.0f}",
                    delta="+5%"
                )
    
    def scan_devices(self, show_spinner: bool = True):
        """Scan for devices from all sources"""
        devices_found = []
        
        # Scan from routers
        for router_name, router_conn in self.router_connections.items():
            if show_spinner:
                with st.spinner(f"Scanning {router_name}..."):
                    devices = router_conn.get_connected_devices()
            else:
                devices = router_conn.get_connected_devices()

            if devices:
                devices_found.extend(devices)
                self.data_processor.add_device_data(devices, router_name)
                
                # Get bandwidth data
                bandwidth = router_conn.get_bandwidth_usage()
                if bandwidth:
                    self.data_processor.add_bandwidth_data(bandwidth, router_name)
        
        # Scan local network
        if show_spinner:
            with st.spinner("Scanning local network..."):
                local_devices = self.network_scanner.scan_local_network(
                    network_range=st.session_state.network_range
                )
        else:
            local_devices = self.network_scanner.scan_local_network(
                network_range=st.session_state.network_range
            )

        if local_devices:
            devices_found.extend(local_devices)
            self.data_processor.add_device_data(local_devices, "Local Scan")

        if st.session_state.monitoring_active:
            st.session_state.last_scan_at = time.time()
        
        return devices_found
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        st.session_state.monitoring_active = True
        st.session_state.last_scan_at = None
        st.success(
            f"Monitoring started. Refresh interval: {st.session_state.refresh_interval} seconds"
        )
    
    def stop_monitoring(self):
        """Stop continuous monitoring"""
        st.session_state.monitoring_active = False
        st.warning("Monitoring stopped")
    
    def export_data(self):
        """Export data to CSV"""
        try:
            devices_df = self.data_processor.get_device_statistics()
            bandwidth_df = self.data_processor.get_bandwidth_trend(hours=24)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if not devices_df.empty:
                devices_df.to_csv(f"network_devices_{timestamp}.csv", index=False)
            
            if not bandwidth_df.empty:
                bandwidth_df.to_csv(f"bandwidth_usage_{timestamp}.csv", index=False)
            
            st.success("Data exported successfully!")
            
        except Exception as e:
            st.error(f"Error exporting data: {e}")
    
    def run(self):
        """Main application runner"""
        # Sidebar
        self.sidebar()

        # Background monitoring on rerun (no threads)
        if st.session_state.monitoring_active:
            last_scan_at = st.session_state.last_scan_at
            now = time.time()
            if last_scan_at is None or (now - last_scan_at) >= st.session_state.refresh_interval:
                self.scan_devices(show_spinner=False)
        
        # Main content
        st.title("🌐 Network Monitoring & Analysis Dashboard")
        
        # Dashboard header
        self.dashboard_header()
        
        st.markdown("---")
        
        # Create tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📱 Device Monitoring",
            "📊 Bandwidth Analysis",
            "🚨 Anomaly Detection",
            "🔮 Predictive Analytics",
            "⚙️ Settings"
        ])
        
        with tab1:
            self.device_monitoring_tab()
        
        with tab2:
            self.bandwidth_analysis_tab()
        
        with tab3:
            self.anomaly_detection_tab()
        
        with tab4:
            self.predictive_analytics_tab()
        
        with tab5:
            self.settings_tab()
        
        # Auto-refresh
        if st.session_state.monitoring_active:
            time.sleep(st.session_state.refresh_interval)
            st.rerun()
    
    def settings_tab(self):
        """Application settings tab"""
        st.subheader("Application Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Data Management**")
            if st.button("Clear All Data"):
                self.data_processor.data = {
                    'devices': [],
                    'bandwidth': [],
                    'connections': [],
                    'alerts': []
                }
                self.data_processor.save_data()
                st.success("All data cleared!")
            
            st.write("**Router Configuration**")
            st.json({
                "router1": {
                    "url": os.getenv('ROUTER1_URL'),
                    "username": os.getenv('ROUTER1_USERNAME'),
                    "password_set": bool(os.getenv('ROUTER1_PASSWORD'))
                },
                "router2": {
                    "url": os.getenv('ROUTER2_URL'),
                    "username": os.getenv('ROUTER2_USERNAME'),
                    "password_set": bool(os.getenv('ROUTER2_PASSWORD'))
                }
            })
        
        with col2:
            st.write("**Network Settings**")
            network_range = st.text_input(
                "Network Range to Scan",
                value=st.session_state.network_range,
                key="network_range"
            )
            
            if st.button("Update Network Range"):
                st.session_state.network_range = network_range
                st.info(f"Network range updated to: {network_range}")
            
            st.write("**Alert Thresholds**")
            high_bw_threshold = st.number_input(
                "High Bandwidth Threshold (Mbps)",
                min_value=10,
                max_value=1000,
                value=100
            )
            
            unknown_device_alert = st.checkbox(
                "Alert on Unknown Devices",
                value=True
            )

# Run the application
if __name__ == "__main__":
    app = NetworkMonitorApp()
    app.run()
