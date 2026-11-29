#!/bin/bash
sudo sed -i 's/^port = 8081$/port = 8080/' /etc/lab/webapp.conf
labctl restart webapp
curl -s http://127.0.0.1:8080/
