import paramiko
import time
import xml.etree.ElementTree as ET
from tool.pather import pather
from tool.logger import logger

class ssh_remote(object):
    def __init__(self, host, username, password, port=22):
        self._logger = logger
        # self._logger.print("ssh_remote init host={} ".format(host))
        self.remote_xml_path = "/etc/ru-controller/aim.xml"
        self.local_xml_path = pather.gen_config_path("aim.xml")
        self._host = host
        self._username = username
        self._password = password
        self._port = port
        self._ssh = paramiko.SSHClient()
        # foolproof: let ssh connect and close in all functions
        
    def file_download(self, remote_path, local_path):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)
        sftp = self._ssh.open_sftp()
        sftp.get(remote_path, local_path)
        sftp.close()
        self._ssh.close()

    def file_upload(self, local_path, remote_path):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)
        sftp = self._ssh.open_sftp()
        sftp.put(local_path, remote_path)
        sftp.close()
        self._ssh.close()

    def online_read(self, remote_path):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._loggerprint(self._host, self._port, self._username, self._password)
        self._ssh.connect(self._host, self._port, self._username, self._password)
        sftp = self._ssh.open_sftp()
        remote_file = sftp.file(remote_path, 'r')
        content = remote_file.read()
        remote_file.close()
        sftp.close()
        self._ssh.close()
        return content

    def online_write(self, remote_path, content):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)
        sftp = self._ssh.open_sftp()
        remote_file = sftp.file(remote_path, 'w')
        remote_file.write(content)
        remote_file.close()
        sftp.close()
        self._ssh.close()

    def write_command(self, command, timeout=10):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)
        
        try:
            stdin, stdout, stderr = self._ssh.exec_command(command, timeout)
            self._logger.print("stdout:{}".format(stdout.read().decode()), "SSH")
            self._logger.print("stderr:{}".format(stderr.read().decode()), "SSH")

            time_start = time.time()
            while not stdout.channel.exit_status_ready() and time.time() - time_start < timeout:
                time.sleep(1)

            exit_status = stdout.channel.recv_exit_status()

        except socket.timeout:
            print("exception, timeout")
            print("stdout:", stdout.read().decode())
            print("stderr:", stderr.read().decode())

        finally:
            self._ssh.close()

    def updata_xml(self, xml_path, dict_data):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)

        xml_content = None

        sftp_client = self._ssh.open_sftp()

        # self._logger.print("xml_path = {}".format(xml_path))
        with sftp_client.open(xml_path, 'r') as file:
            xml_content = file.read()

        tree = ET.ElementTree(ET.fromstring(xml_content))
        # self._logger.print("tree = {}".format(tree))

        root = tree.getroot()
        # self._logger.print("root = {}".format(root))

        for k, v in dict_data.items():
            if isinstance(v, list):
                for element in root.iter(k):
                    if v[1] == element.text[:len(v[1])]:
                        element.text = v[0]
                        break
            else:
                target_element = root.find(k)
                if target_element is not None:
                    target_element.text = v
            

        modified_xml_content = ET.tostring(root, encoding='unicode')
        with sftp_client.open(xml_path, 'w') as file:
            file.write(modified_xml_content)
        
        self._ssh.close()

    def due_reset_instru_config_xml(self):
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self._ssh.connect(self._host, self._port, self._username, self._password)


        xml_path = "C:\\Users\\Administrator\\Documents\\Keysight\\Open RAN Studio\\InstrumentConfig.xml"
        tag = ".//PortAddressList"

        xml_content = None

        sftp_client = self._ssh.open_sftp()

        with sftp_client.open(xml_path, 'r') as file:
            xml_content = file.read()

        tree = ET.ElementTree(ET.fromstring(xml_content))

        root = tree.getroot()

        target_element = root.find(tag)
        temp = target_element.text
        temp = ' '.join(sorted(set(temp.split()), key=temp.split().index))
        target_element.text = temp

        modified_xml_content = ET.tostring(root, encoding='unicode')
        with sftp_client.open(xml_path, 'w') as file:
            file.write(modified_xml_content)
        
        self._ssh.close()

