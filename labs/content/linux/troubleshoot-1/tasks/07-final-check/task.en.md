# Final check: the reports service

This is the practical check of the module, and it is a new scenario. No hints about the cause, only the goal.

The service `reports` must answer on port `8085`, and it does not even start. Use what you learned: its config is `/etc/lab/reports.conf`, you control it with `labctl`, and its log is in `/var/log/lab/reports.log`. Its data folder is `/srv/reports`.

Find every problem, fix each one in the safest way, and bring the service up. Then check it with `curl http://127.0.0.1:8085/`: it should print `reports ok`.

The service must be able to read its data folder, but the folder must not be open for writing to everybody.
