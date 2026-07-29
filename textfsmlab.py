import os
import re
import warnings
from netmiko import ConnectHandler

warnings.filterwarnings("ignore")

# --- GLOBAL VARIABLES & CREDENTIALS ---
USERNAME = "admin"
PRIVATE_KEY = os.path.abspath(r".\secret\private")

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
    },
    "S1": {
        "device_type": "cisco_ios",
        "host": "172.31.120.3",
        "username": USERNAME,
        "use_keys": True,
        "key_file": PRIVATE_KEY,
        "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
    }
}

def normalize_intf(intf):
    """
    Normalizes interface names like 'Gig 0/1' or 'GigabitEthernet0/1' to 'G0/1'.
    """
    intf = re.sub(r"^Gig(?:abitEthernet)?\s*", "G", intf, flags=re.IGNORECASE)
    intf = re.sub(r"^Gi\s*", "G", intf, flags=re.IGNORECASE)
    return intf

def generate_descriptions(hostname, cdp_data):
    """
    Generates interface descriptions based on CDP data and static topology rules.
    """
    descriptions = {}

    # 1. Apply Static Topology Rules
    if hostname == "R1":
        descriptions["G0/1"] = "Connect to PC"
    elif hostname == "R2":
        descriptions["G0/3"] = "Connect to WAN"
    elif hostname == "S1":
        descriptions["G1/1"] = "Connect to PC"

    # 2. Apply Dynamic CDP Rules
    for entry in cdp_data:
        # Use the correct keys from ntc-templates
        neighbor = entry.get("neighbor", "")
        
        # Ignore management switch (S0)
        if "S0" in neighbor:
            continue
            
        local_intf = normalize_intf(entry.get("local_interface", ""))
        remote_intf = normalize_intf(entry.get("neighbor_interface", ""))
        remote_dev = neighbor.split(".")[0] # Strip domain names if present
        
        if local_intf and remote_intf and remote_dev:
            descriptions[local_intf] = f"Connect to {remote_intf} of {remote_dev}"

    return descriptions

def configure_device(device_name, device_params):
    print(f"\n{'='*50}")
    print(f"Configuring {device_name} ({device_params['host']})")
    print(f"{'='*50}")
    
    try:
        with ConnectHandler(**device_params) as net_connect:
            print("[+] Connected. Fetching CDP neighbors via TextFSM...")
            
            # Fetch structured data utilizing ntc-templates
            cdp_data = net_connect.send_command("show cdp neighbors", use_textfsm=True)
            
            if isinstance(cdp_data, str):
                print("[-] TextFSM parsing failed. Returning raw string. Is NET_TEXTFSM exported?")
                return

            # Generate descriptions using our TDD-verified function
            descriptions = generate_descriptions(device_name, cdp_data)
            
            if not descriptions:
                print("[-] No descriptions to configure.")
                return

            # Build Netmiko config set
            config_commands = []
            for intf, desc in descriptions.items():
                config_commands.append(f"interface {intf}")
                config_commands.append(f"description {desc}")
                print(f"[*] Prepared: interface {intf} -> description {desc}")

            print("[*] Pushing configurations...")
            output = net_connect.send_config_set(config_commands)
            print(output)
            
            net_connect.save_config()
            print(f"[+] Saved configuration on {device_name}.")
            
    except Exception as e:
        print(f"[-] Failed to configure {device_name}: {e}")

if __name__ == "__main__":
    # Ensure you have run: pytest test_textfsm.py -v
    for name, params in devices.items():
        configure_device(name, params)