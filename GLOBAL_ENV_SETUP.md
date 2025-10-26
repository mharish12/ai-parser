```shell
sudo mkdir -p /opt/python_venv
sudo chown "$USER":"$USER" /opt/python_venv
#or
sudo chown "$USER":staff /opt/python_venv
python3 -m venv /opt/python_venv/global

source /opt/python_venv/global/bin/activate


```