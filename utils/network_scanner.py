import subprocess
from datetime import datetime
import time
import threading
from typing import Dict, List
import nmap
import netifaces

class NetworkScanner:
    def __init__(self):
        self.nm = None
        self.nmap_error = None
        try:
            self.nm = nmap.PortScanner()
        except Exception as e:
            self.nmap_error = str(e)
        self.devices = []
        self.scan_lock = threading.Lock()
    
    def scan_local_network(self, network_range: str = "192.168.0.0/24") -> List[Dict]:
        """Scan local network for active devices"""
        try:
            if self.nm is None:
                print(f"Nmap unavailable, skipping local scan: {self.nmap_error}")
                return []

            print(f"Scanning network: {network_range}")
            self.nm.scan(hosts=network_range, arguments='-sn -T4')
            
            devices = []
            for host in self.nm.all_hosts():
                mac = self.nm[host]['addresses'].get('mac', 'Unknown')
                vendor_map = self.nm[host].get('vendor', {})
                if isinstance(vendor_map, dict):
                    manufacturer = vendor_map.get(mac, 'Unknown')
                else:
                    manufacturer = 'Unknown'

                device_info = {
                    'ip': host,
                    'mac': mac,
                    'hostname': self.nm[host].hostname() or 'Unknown',
                    'status': 'online',
                    'last_seen': datetime.now(),
                    'device_type': 'Unknown',
                    'manufacturer': manufacturer,
                    'connection_type': 'Unknown',
                    'signal_strength': None,
                    'connection_time': None,
                    'upload_speed': None,
                    'download_speed': None,
                    'os': self._detect_os(host)
                }
                devices.append(device_info)
            
            with self.scan_lock:
                self.devices = devices
            
            return devices
            
        except Exception as e:
            print(f"Scan error: {e}")
            return []
    
    def _detect_os(self, ip: str) -> str:
        """Attempt to detect operating system"""
        try:
            # Simple OS detection based on TTL
            response = subprocess.run(
                ['ping', '-c', '1', '-W', '1', ip],
                capture_output=True,
                text=True
            )
            
            if 'ttl=64' in response.stdout.lower():
                return 'Linux/Mac'
            elif 'ttl=128' in response.stdout.lower():
                return 'Windows'
            else:
                return 'Unknown'
                
        except:
            return 'Unknown'
    
    def get_network_interfaces(self) -> List[Dict]:
        """Get available network interfaces"""
        interfaces = []
        
        try:
            for iface in netifaces.interfaces():
                addrs = netifaces.ifaddresses(iface)
                if netifaces.AF_INET in addrs:
                    ip_info = addrs[netifaces.AF_INET][0]
                    interfaces.append({
                        'interface': iface,
                        'ip': ip_info.get('addr'),
                        'netmask': ip_info.get('netmask'),
                        'broadcast': ip_info.get('broadcast')
                    })
        except:
            pass
        
        return interfaces
    
    def continuous_monitoring(self, interval: int = 60):
        """Continuously monitor network"""
        while True:
            self.scan_local_network()
            time.sleep(interval)
