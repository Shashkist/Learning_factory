#!/bin/sh
# Leaves the home without ~/hello; safe to run again.
# Root has no DAC override here (D45), so the student removes it.
su student -s /bin/sh -c 'rm -rf /home/student/hello' </dev/null
exit $?
