import sys
import subprocess


def main():
    if len(sys.argv) < 3:
        print("Usage: python setUpCloud.py <cloud_provider> <properties_file_path>")
        print("Example: python setUpCloud.py azure setUpAzure.properties")
        print("Example: python setUpCloud.py oci setUpOCI.properties")
        print("Example: python setUpCloud.py gcp setUpGCP.properties")
        return

    cloud_provider = sys.argv[1].lower()
    #argument = sys.argv[2]

    if cloud_provider == 'oci':
        script_name = 'user-scripts/setUpOCI.py'
    elif cloud_provider == 'azure':
        script_name = 'user-scripts/setUpAzure.py'
    elif cloud_provider == 'gcp':
        script_name = 'user-scripts/setUpGCP.py'
    elif cloud_provider == 'aws':
        script_name = 'user-scripts/setUpAWS.py'
    else:
        print("Invalid cloud provider. Use 'azure' or 'oci' or 'gcp' or 'aws'.")
        return

    try:
        subprocess.run([sys.executable, script_name, *sys.argv[2:]], check=True)
    except subprocess.CalledProcessError as e:
        pass


if __name__ == "__main__":
    main()