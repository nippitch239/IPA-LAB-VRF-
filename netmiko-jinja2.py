import os
import warnings
from netmiko import ConnectHandler, NetmikoAuthenticationException, NetmikoTimeoutException
from jinja2 import Environment, DictLoader

# Suppress cryptography warnings
warnings.filterwarnings("ignore")

# --- GLOBAL VARIABLES & CREDENTIALS ---
USERNAME = "admin"
PRIVATE_KEY = os.path.abspath(r".\secret\private")

JINJA_TEMPLATES = {
    "vty_acl": """
ip access-list standard MGT_ACCESS
 permit {{ mgmt_subnet }}
 permit {{ lab306_subnet }}
 deny any
line vty 0 4
 access-class MGT_ACCESS in
exit
""",

    "S1": """
vlan {{ vlan_id }}
 name {{ vlan_name }}
exit
interface {{ access_intf }}
 switchport mode access
 switchport access vlan {{ vlan_id }}
exit
interface vlan {{ vlan_id }}
 ip address {{ vlan_ip }} {{ vlan_mask }}
 no shut
exit
{% include 'vty_acl' %}
""",

    "R1": """
router ospf 1 vrf control-data
 router-id {{ router_id }}
 network {{ ospf_data_net }} area 0
 network {{ ospf_area1_net }} area 1
exit
interface {{ data_intf }}
 vrf forwarding control-data
 ip address {{ intf_ip }} {{ intf_mask }}
exit
ip route vrf control-data 0.0.0.0 0.0.0.0 {{ default_gw }}
{% include 'vty_acl' %}
""",

    "R2": """
router ospf 1
 router-id {{ router_id }}
 network {{ ospf_data_net }} area 0
 network {{ ospf_area1_net }} area 1
 default-information originate
exit
ip name-server vrf control-data 8.8.8.8
ip name-server vrf control-data 1.1.1.1
ip dns server
ip dns view vrf control-data default
ip route 0.0.0.0 0.0.0.0 {{ default_gw_intf }}
access-list 1 permit any
ip nat inside source list 100 interface {{ nat_out_intf }} vrf control-data overload
interface {{ nat_out_intf }}
 vrf forwarding control-data
 ip address dhcp
 ip nat outside
exit
interface {{ nat_in_intf }}
 vrf forwarding control-data
 ip address {{ intf_ip }} {{ intf_mask }}
 ip nat inside
exit
{% include 'vty_acl' %}
"""
}

# Initialize Jinja2 Environment
env = Environment(loader=DictLoader(JINJA_TEMPLATES))

# --- DEVICE INVENTORY & VARIABLES ---
# Shared variables injected into multiple templates
common_vars = {
    "mgmt_subnet": "172.31.120.0 0.0.0.15",
    "lab306_subnet": "10.30.6.0 0.0.1.255",
    "ospf_data_net": "10.101.0.0 0.0.0.255",
}

# Inventory contains Netmiko connection params, the template to use, and device-specific variables
devices = {
    "S1": {
        "netmiko": {
            "device_type": "cisco_ios",
            "host": "172.31.120.3",
            "username": USERNAME,
            "use_keys": True,
            "key_file": PRIVATE_KEY,
            "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
        },
        "template": "S1",
        "vars": {
            **common_vars,
            "vlan_id": "101",
            "vlan_name": "CONTROL_DATA_PLANE",
            "access_intf": "g0/1",
            "vlan_ip": "10.101.1.254",
            "vlan_mask": "255.255.255.0"
        }
    },
    "R1": {
        "netmiko": {
            "device_type": "cisco_ios",
            "host": "172.31.120.4",
            "username": USERNAME,
            "use_keys": True,
            "key_file": PRIVATE_KEY,
            "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
        },
        "template": "R1",
        "vars": {
            **common_vars,
            "router_id": "1.1.1.1",
            "ospf_area1_net": "192.168.10.0 0.0.0.255",
            "data_intf": "g0/2",
            "intf_ip": "10.101.0.2",
            "intf_mask": "255.255.255.0",
            "default_gw": "10.101.0.1"
        }
    },
    "R2": {
        "netmiko": {
            "device_type": "cisco_ios",
            "host": "172.31.120.5",
            "username": USERNAME,
            "use_keys": True,
            "key_file": PRIVATE_KEY,
            "disabled_algorithms": dict(pubkeys=["rsa-sha2-256", "rsa-sha2-512"])
        },
        "template": "R2",
        "vars": {
            **common_vars,
            "router_id": "2.2.2.2",
            "ospf_area1_net": "10.101.1.0 0.0.0.255",
            "default_gw_intf": "GigabitEthernet0/3",
            "nat_out_intf": "GigabitEthernet0/3",
            "nat_in_intf": "GigabitEthernet0/2",
            "intf_ip": "10.101.1.1",
            "intf_mask": "255.255.255.0"
        }
    }
}

# --- EXECUTION ENGINE ---
def push_config(device_name, device_info):
    print(f"\n{'='*40}")
    print(f"Preparing configuration for {device_name} ({device_info['netmiko']['host']})...")
    print(f"{'='*40}")
    
    try:
        # 1. Render the Jinja2 template for this device
        template = env.get_template(device_info['template'])
        rendered_config = template.render(device_info['vars'])
        
        # 2. Convert rendered string into a list of commands, ignoring empty lines
        commands = [cmd.strip() for cmd in rendered_config.splitlines() if cmd.strip()]
        
        if not commands:
            print(f"[-] No valid configuration generated for {device_name}")
            return

        # 3. Establish connection and push configurations
        with ConnectHandler(**device_info['netmiko']) as net_connect:
            print(f"[+] Successfully connected to {device_name}")
            print(f"[*] Pushing {len(commands)} lines of configuration...")
            
            output = net_connect.send_config_set(commands)
            print(output)
            
            net_connect.save_config()
            print(f"[+] Configuration saved on {device_name}")

    except NetmikoAuthenticationException:
        print(f"[-] Authentication failed on {device_name}. Check SSH keys.")
    except NetmikoTimeoutException:
        print(f"[-] Connection timed out on {device_name}. Is it reachable?")
    except Exception as e:
        print(f"[-] An error occurred on {device_name}: {e}")

if __name__ == "__main__":
    # Ensure Jinja2 is installed
    try:
        import jinja2
    except ImportError:
        print("Jinja2 is missing. Please install it using: pip install jinja2")
        exit(1)

    for name, info in devices.items():
        push_config(name, info)