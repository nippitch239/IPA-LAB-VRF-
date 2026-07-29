import paramiko
import os
import time
import warnings

warnings.filterwarnings("ignore", category=UserWarning, module="paramiko")
warnings.filterwarnings("ignore", category=DeprecationWarning)

def get_config_via_enable_shell(display_name, hostname, username, key_path, enable_password):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    print(f"\nConnecting to {display_name} ({hostname})...")
    try:
        client.connect(
            hostname=hostname,
            port=22,
            username=username,
            key_filename=key_path,
            look_for_keys=False,
            allow_agent=False
        )
        
        # 1. Open the interactive shell
        shell = client.invoke_shell()
        time.sleep(1)
        
        # Clear out the initial login banner/autocommand output from the buffer
        if shell.recv_ready():
            shell.recv(65535)
            
        # 2. Elevate to Privileged EXEC mode (Enable mode)
        print("Elevating privileges to enable mode...")
        shell.send("enable\n")
        time.sleep(0.5)
        
        # Send the enable password
        shell.send(f"{enable_password}\n")
        time.sleep(1)
        
        # 3. Send commands now that we are privileged
        print("Sending configuration commands...")
        shell.send("terminal length 0\n")
        time.sleep(0.5)
        
        shell.send("show running-config\n")
        # Give the router enough time to dump the whole configuration into the buffer
        time.sleep(3) 
        
        # 4. Read the complete data from the shell buffer
        output = ""
        while shell.recv_ready():
            output += shell.recv(65535).decode('utf-8', errors='ignore')
            time.sleep(0.5)
            
        if output:
            # Check if we successfully got the config or got denied
            if "Current configuration" in output or "version" in output:
                print(f"--- Successfully fetched config from {display_name} ---")
                
                # Clean up the output text to isolate the actual configuration
                clean_output = output.split("show running-config")[-1].strip()
                
                # Save the configuration directly to a local text file
                filename = f"{display_name}_running_config.txt"
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(clean_output)
                print(f"Saved configuration to: {os.path.abspath(filename)}")
            else:
                print(f"Failed to get running-config. Device output:\n{output[:500]}")
            
    except Exception as e:
        print(f"Failed to fetch config on {display_name}: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    SSH_USER = "admin" 
    PRIVATE_KEY_PATH = os.path.expanduser(r'.\secret\privatee') 
    ENABLE_PASSWORD = "cisco"  # <--- Make sure this matches your router's enable secret
    
    # Run the interactive shell function for R0
    get_config_via_enable_shell('R0', '172.31.120.1', SSH_USER, PRIVATE_KEY_PATH, ENABLE_PASSWORD)