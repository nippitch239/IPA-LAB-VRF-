import paramiko
import os
import time
import warnings

warnings.filterwarnings("ignore")


# Device inventory
devices = {
    "R0": "172.31.120.1",
    "R1": "172.31.120.4",
    "R2": "172.31.120.5",
    "S0": "172.31.120.2",
    "S1": "172.31.120.3"
}


USERNAME = "admin"

# OpenSSH private key exported from PuTTYgen
PRIVATE_KEY = os.path.expanduser(
    r".\secret\private"
)


def ssh_login(device_name, ip_address):

    print("\n================================")
    print(f"Connecting to {device_name} ({ip_address})")
    print("================================")

    client = paramiko.SSHClient()

    # Accept GNS3 router host keys automatically
    client.set_missing_host_key_policy(
        paramiko.AutoAddPolicy()
    )

    try:

        # Load RSA private key
        key = paramiko.RSAKey.from_private_key_file(
            PRIVATE_KEY
        )

        print("Key fingerprint:")
        print(key.get_fingerprint().hex(":"))


        # Paramiko SSH connection
        client.connect(
            hostname=ip_address,
            port=22,
            username=USERNAME,
            pkey=key,
            look_for_keys=False,
            allow_agent=False,
            timeout=10,
            disabled_algorithms={
                "pubkeys": [
                    "rsa-sha2-256",
                    "rsa-sha2-512"
                ]
            }
        )


        print(f"SSH login successful: {device_name}")


        # Cisco IOS shell
        shell = client.invoke_shell()

        time.sleep(1)


        # Disable paging
        shell.send(
            "terminal length 0\n"
        )

        time.sleep(1)


        # Command to execute
        shell.send(
            "show version\n"
        )

        time.sleep(3)


        output = ""

        while shell.recv_ready():

            output += shell.recv(65535).decode(
                "utf-8",
                errors="ignore"
            )


        print("\n----- OUTPUT -----")
        print(output[:1500])


    except paramiko.AuthenticationException:

        print(
            f"Authentication failed on {device_name}"
        )


    except paramiko.SSHException as error:

        print(
            f"SSH error on {device_name}: {error}"
        )


    except Exception as error:

        print(
            f"Connection error on {device_name}: {error}"
        )


    finally:

        client.close()

        print(
            f"Connection closed: {device_name}"
        )



# Main program
if __name__ == "__main__":

    for name, ip in devices.items():

        ssh_login(
            name,
            ip
        )