import paramiko

def scp_file(local_path, remote_path, hostname, port, username, password):
    try:
        # 创建SSH客户端对象
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # 连接到远程主机
        ssh.connect(hostname=hostname, port=port, username=username, password=password)
        
        # 创建SFTP客户端对象
        sftp = ssh.open_sftp()
        
        # 执行文件传输
        # sftp.put(local_path, remote_path)  # 上传本地文件到远程主机
        sftp.get(remote_path, local_path)  # 从远程主机下载文件到本地

        # 关闭SFTP客户端
        sftp.close()
        
        # 关闭SSH客户端
        ssh.close()
        
        print("File transfer successful!")
    except Exception as e:
        print("Error occurred:", str(e))

# 示例使用
# scp root@192.168.17.84:/home/root/rtn_message.txt /Users/yofan/Documents/due/
local_file_path = '/Users/yofan/Documents/due/rtn_message.txt'
local_file_path = '/home1/evan/ats_due/rtn_message.txt'
remote_file_path = '/home/root/rtn_message.txt'
remote_host = '192.168.17.84'
remote_port = 22  # 默认SSH端口为22
remote_username = 'root'
remote_password = 'analog'

scp_file(local_file_path, remote_file_path, remote_host, remote_port, remote_username, remote_password)
