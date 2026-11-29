# A log that fills the disk

An alert says that the disk is filling up. The guilty folder is `/var/log/lab`: it holds root-owned logs, and one process writes to one of them all the time.

Find the biggest file in `/var/log/lab` with `du`, and empty it, without deleting it: the process that writes to it keeps the file open and must keep working. The other logs are evidence and stay as they are. You need `sudo` for these files.

Hint: `du -a /var/log/lab` lists every file with its size, and `sort -n` puts the biggest last. The biggest is not always the one that looks the most suspicious by its name.
