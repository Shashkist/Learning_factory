#!/bin/bash
jq . ~/app/settings.json
sed -i 's/"workers": 4$/"workers": 4,/' ~/app/settings.json
jq . ~/app/settings.json
