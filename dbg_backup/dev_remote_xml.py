from tool.ssh_remote import ssh_remote



remote_file_path = '/Users/yofan/cufw.xml'
remote_host = 'localhost'
remote_username = 'yofan'
remote_password = '!Trtr123454'
ssh = ssh_remote(remote_host, remote_username, remote_password)

# import paramiko
# ssh = paramiko.SSHClient()
# ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
# ssh.connect(remote_host, port=22, username=remote_username, password=remote_password)
# # ssh.connect("localhost", port=22, username=remote_username, password=remote_password)
# sftp = ssh.open_sftp()
# with sftp.file(remote_file_path, 'r') as remote_file:
#     content = remote_file_path.read()
# sftp.close()
# ssh.close()



xml_content = ssh.online_read(remote_file_path)

import xml.etree.ElementTree as ET
root = ET.fromstring(xml_content)
key_element = root.find('.//parameters/test-case')
if key_element is not None:
    key_element.text = '200'
new_xml_content = ET.tostring(root, encoding='utf-8')

ssh.online_write(remote_file_path, new_xml_content)







