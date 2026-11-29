#!/bin/bash
labctl start reports
cat /var/log/lab/reports.log
sudo sed -i 's/^port = 8805$/port = 8085/' /etc/lab/reports.conf
sudo chmod 755 /srv/reports
labctl restart reports
curl -s http://127.0.0.1:8085/
