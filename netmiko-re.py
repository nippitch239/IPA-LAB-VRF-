import os
import re
import warnings
from netmiko import ConnectHandler, NetmikoAuthenticationException, NetmikoTimeoutException

# Suppress cryptography warnings
warnings.filterwarnings("ignore")

# --- GLOBAL VARIABLES & CREDENTIALS ---
USERNAME = "admin"
PRIVATE_KEY = os.path.abspath(r".\secret\private")

# --- DEVICE INVENTORY ---
devices = {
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

# --- REGEX PATTERNS ---
# Matches: "Router uptime is 3 days, 4 hours, 2 minutes" -> captures everything after "uptime is "
UPTIME_PATTERN = re.compile(r"uptime is\s+(.+)")

# Matches lines from 'show ip interface brief' where Status and Protocol are both 'up'
# Group 1: Interface Name (e.g., GigabitEthernet0/1)
# Group 2: IP Address (e.g., 10.101.0.2 or unassigned)
ACTIVE_INTF_PATTERN = re.compile(r"^(\S+)\s+(\S+)\s+(?:YES|NO)\s+\S+\s+up\s+up")

def get_device_info(device_name, device_params):
    print(f"\n{'='*50}")
    print(f"Connecting to {device_name} ({device_params['host']})...")
    print(f"{'='*50}")
    
    try:
        with ConnectHandler(**device_params) as net_connect:
            print(f"[+] Successfully connected to {device_name}")
            
            # --- 1. Fetch and Parse Uptime ---
            sh_version_out = net_connect.send_command("show version")
            uptime_match = UPTIME_PATTERN.search(sh_version_out)
            
            uptime = uptime_match.group(1) if uptime_match else "Uptime not found"
            print(f"\n[ System Uptime ]: {uptime}")
            
            # --- 2. Fetch and Parse Active Interfaces ---
            sh_ip_int_out = net_connect.send_command("show ip interface brief")
            
            print("\n[ Active Interfaces (Up/Up) ]:")
            print(f"{'Interface':<25} | {'IP Address':<15}")
            print("-" * 43)
            
            active_count = 0
            # Parse line by line using Regex
            for line in sh_ip_int_out.splitlines():
                match = ACTIVE_INTF_PATTERN.search(line)
                if match:
                    intf_name = match.group(1)
                    ip_address = match.group(2)
                    print(f"{intf_name:<25} | {ip_address:<15}")
                    active_count += 1
                    
            if active_count == 0:
                print("No active interfaces found.")
            else:
                print(f"\nTotal active interfaces: {active_count}")
                
    except NetmikoAuthenticationException:
        print(f"[-] Authentication failed on {device_name}. Check SSH keys.")
    except NetmikoTimeoutException:
        print(f"[-] Connection timed out on {device_name}. Is it reachable?")
    except Exception as e:
        print(f"[-] An error occurred on {device_name}: {e}")

if __name__ == "__main__":
    for name, params in devices.items():
        get_device_info(name, params)