#!/bin/bash
sudo sed -i 's/^port = 9000$/port = 9100/' /etc/lab/shop-metrics.conf
labctl start shop-metrics
curl -s http://127.0.0.1:9100/
curl -s http://127.0.0.1:9000/
