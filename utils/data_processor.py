import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from typing import Dict, List, Tuple
import pickle
import os

class DataProcessor:
    def __init__(self, data_file: str = "data/network_data.db"):
        self.data_file = data_file
        self.load_data()
    
    def load_data(self):
        """Load or initialize data storage"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'rb') as f:
                    self.data = pickle.load(f)
            else:
                self.data = {
                    'devices': [],
                    'bandwidth': [],
                    'connections': [],
                    'alerts': []
                }
        except:
            self.data = {
                'devices': [],
                'bandwidth': [],
                'connections': [],
                'alerts': []
            }
    
    def save_data(self):
        """Save data to file"""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, 'wb') as f:
            pickle.dump(self.data, f)
    
    def add_device_data(self, devices: List[Dict], source: str):
        """Add device data to storage"""
        timestamp = datetime.now()
        
        for device in devices:
            device_record = {
                'timestamp': timestamp,
                'source': source,
                'ip': device.get('ip'),
                'mac': device.get('mac'),
                'hostname': device.get('hostname'),
                'device_type': device.get('device_type'),
                'manufacturer': device.get('manufacturer'),
                'connection_type': device.get('connection_type'),
                'signal_strength': device.get('signal_strength'),
                'connection_time': device.get('connection_time'),
                'upload_speed': device.get('upload_speed'),
                'download_speed': device.get('download_speed')
            }
            self.data['devices'].append(device_record)
        
        self.save_data()
    
    def add_bandwidth_data(self, bandwidth: Dict, source: str):
        """Add bandwidth data to storage"""
        timestamp = datetime.now()
        
        bandwidth_record = {
            'timestamp': timestamp,
            'source': source,
            'total_upload': bandwidth.get('total_upload'),
            'total_download': bandwidth.get('total_download'),
            'upload_rate': bandwidth.get('upload_rate'),
            'download_rate': bandwidth.get('download_rate')
        }
        
        self.data['bandwidth'].append(bandwidth_record)
        self.save_data()
    
    def get_device_statistics(self) -> pd.DataFrame:
        """Get device usage statistics"""
        if not self.data['devices']:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.data['devices'])
        
        # Calculate statistics
        stats = df.groupby('mac').agg({
            'hostname': 'last',
            'device_type': 'last',
            'upload_speed': ['mean', 'max', 'min'],
            'download_speed': ['mean', 'max', 'min'],
            'timestamp': 'count'
        }).round(2)
        
        stats.columns = ['hostname', 'device_type', 'avg_upload', 'max_upload', 
                        'min_upload', 'avg_download', 'max_download', 'min_download', 
                        'connection_count']
        
        return stats.reset_index()
    
    def get_bandwidth_trend(self, hours: int = 24) -> pd.DataFrame:
        """Get bandwidth trend over time"""
        if not self.data['bandwidth']:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.data['bandwidth'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Filter for last N hours
        cutoff = datetime.now() - timedelta(hours=hours)
        df = df[df['timestamp'] > cutoff]
        
        return df
    
    def detect_anomalies(self) -> List[Dict]:
        """Detect anomalous network activity"""
        anomalies = []
        
        if not self.data['devices']:
            return anomalies
        
        df = pd.DataFrame(self.data['devices'])
        
        # Example anomaly detection rules
        # 1. High bandwidth usage
        high_bw_threshold = 100  # Mbps
        high_bw_devices = df[
            (df['download_speed'] > high_bw_threshold) | 
            (df['upload_speed'] > high_bw_threshold)
        ]
        
        for _, device in high_bw_devices.iterrows():
            anomalies.append({
                'type': 'High Bandwidth',
                'device': device['hostname'],
                'value': max(device['download_speed'], device['upload_speed']),
                'timestamp': device['timestamp'],
                'severity': 'High'
            })
        
        # 2. Unknown devices
        unknown_devices = df[df['manufacturer'].isna() | (df['manufacturer'] == 'Unknown')]
        for _, device in unknown_devices.iterrows():
            anomalies.append({
                'type': 'Unknown Device',
                'device': device['hostname'],
                'value': 'Unknown manufacturer',
                'timestamp': device['timestamp'],
                'severity': 'Medium'
            })
        
        return anomalies
    
    def get_connection_patterns(self) -> Dict:
        """Analyze connection patterns"""
        if not self.data['devices']:
            return {}
        
        df = pd.DataFrame(self.data['devices'])
        df['hour'] = pd.to_datetime(df['timestamp']).dt.hour
        
        patterns = {
            'peak_hours': df['hour'].value_counts().head(3).to_dict(),
            'device_types': df['device_type'].value_counts().to_dict(),
            'connection_types': df['connection_type'].value_counts().to_dict(),
            'avg_devices_online': len(df['mac'].unique())
        }
        
        return patterns