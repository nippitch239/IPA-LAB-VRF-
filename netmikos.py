import os
import warnings
from netmiko import ConnectHandler, NetmikoAuthenticationException, NetmikoTimeoutException

# Suppress cryptography warnings
warnings.filterwarnings("ignore")

# --- GLOBAL VARIABLES & PLACEHOLDERS ---
# Define the paths and credentials
USERNAME = "admin"
PRIVATE_KEY = os.path.abspath(r".\secret\private")

# Define network placeholders
MGMT_SUBNET = "172.31.120.0 0.0.0.15" 
LAB306_SUBNET = "10.30.6.0 0.0.1.255" 
OSPF_DATA_NET = "10.101.0.0 0.0.0.255" #area 0

# --- CONFIGU ACLs ---
VTY_ACL_CONFIG = [
    "ip access-list standard MGT_ACCESS",
    f"permit {MGMT_SUBNET}",
    f"permit {LAB306_SUBNET}",
    "deny any",
    "line vty 0 4",
    "access-class MGT_ACCESS in",
    "exit"
]

CONFIG_MAP = {
    "S1": [
        "vlan 101",
        "name CONTROL_DATA_PLANE",
        "exit",
        "int g0/1",
        "switchport mode access",
        "switchport access vlan 101",
        "exit"
        
        "int vlan 101",
        "ip address 10.101.1.254 255.255.255.0",
        "no shut",
        "exit"
        
        
    ] + VTY_ACL_CONFIG,

    "R1": [
        "router ospf 1 vrf control-data",
        "router-id 1.1.1.1",
        f"network {OSPF_DATA_NET} area 0",
        "network 192.168.10.0 0.0.0.255 area 1",
        "exit",
        "interface g0/2",
        "vrf forwarding control-data",
        "ip address 10.101.0.2 255.255.255.0",
        "exit",
        "ip route vrf control-data 0.0.0.0 0.0.0.0 10.101.0.1"
    ] + VTY_ACL_CONFIG, 

    "R2": [
        
        "router ospf 1",
        "router-id 2.2.2.2",
        f"network {OSPF_DATA_NET} area 0",
        "network 10.101.1.0 0.0.0.255 area 1",
        "default-information originate",
        "exit",
        
        
        "ip name-server vrf control-data 8.8.8.8",
        "ip name-server vrf control-data 1.1.1.1",
        "ip dns server",
        "ip dns view vrf control-data default",
        "ip route 0.0.0.0 0.0.0.0 GigabitEthernet0/3",
        
        "access-list 1 permit any",
        "ip nat inside source list 100 interface GigabitEthernet0/3 vrf control-data overload",
        
        "interface GigabitEthernet0/3",
        "vrf forwarding control-data",
        "ip address dhcp",
        "ip nat outside",
        "exit",
        
        "interface GigabitEthernet0/2",
        "vrf forwarding control-data"
        "ip address 10.101.1.1 255.255.255.0"
        "ip nat inside",
        "exit"
    ] + VTY_ACL_CONFIG
}

# --- DEVICE INVENTORY ---
# Netmiko device templates
devices = {
    "S1": {
        "device_type": "cisco_ios",
        "host": "172.31.120.3",
        "username": USERNAME,
        "use_keys": True,
        "key_file": PRIVATE_KEY,
        "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"]) # Legacy key support
    },
    "R1": {
        "device_type": "cisco_ios",
        "host": "172.31.120.4",
        "username": USERNAME,
        "use_keys": True,
        "key_file": PRIVATE_KEY,
        "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
    },
    "R2": {
        "device_type": "cisco_ios",
        "host": "172.31.120.5",
        "username": USERNAME,
        "use_keys": True,
        "key_file": PRIVATE_KEY,
        "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
    }
}

def push_config(device_name, device_params):
    print(f"\n{'='*40}")
    print(f"Connecting to {device_name} ({device_params['host']})...")
    print(f"{'='*40}")
    
    try:
        # Establish connection using Netmiko
        with ConnectHandler(**device_params) as net_connect:
            print(f"[+] Successfully connected to {device_name}")
            
            # Fetch the specific configuration list for this device
            commands = CONFIG_MAP.get(device_name, [])
            
            if commands:
                print(f"[*] Pushing configurations to {device_name}...")
                
                # Send configuration set automatically enters config mode (conf t)
                output = net_connect.send_config_set(commands)
                print(output)
                
                # Save configuration
                net_connect.save_config()
                print(f"[+] Configuration saved on {device_name}")
            else:
                print(f"[-] No configurations defined for {device_name}")

    except NetmikoAuthenticationException:
        print(f"[-] Authentication failed on {device_name}. Check SSH keys.")
    except NetmikoTimeoutException:
        print(f"[-] Connection timed out on {device_name}. Is it reachable?")
    except Exception as e:
        print(f"[-] An error occurred on {device_name}: {e}")

if __name__ == "__main__":
    for name, params in devices.items():
        push_config(name, params)