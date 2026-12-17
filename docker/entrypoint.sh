#!/bin/sh
# ai4bharat downloads its models to ~/.AI4Bharat_Xlit_Models (-> /models/ai4bharat) when its package folder is
# read-only, but expects the lang_list.txt files it ships to be there too. Seed them into the (possibly empty)
# volume without overwriting anything already downloaded.
set -e
mkdir -p /models/ai4bharat
cp -Rn /opt/ai4bharat-seed/. /models/ai4bharat/ 2>/dev/null || true
exec "$@"
