#!/bin/sh
# Fetch inputs not stored in git. EMIT plume metadata (data/raw/emit) IS in git; refetching it needs an
# Earthdata token in ~/.config/earthdata/token:  python3 -I src/fetch_emit.py data/raw/emit -130 14 -60 56
set -e
mkdir -p data/raw/ne
[ -f data/raw/ne/ne_50m_admin_0_countries.geojson ] || curl -s -L -o data/raw/ne/ne_50m_admin_0_countries.geojson "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
( cd data/raw/ne && echo "3e458fc036ad0a66411f2c1e6cac49c5d7bfb81cb1123bc513b22511a2b7fdeb  ne_50m_admin_0_countries.geojson" | shasum -a 256 -c - )
mkdir -p data/raw/ghgrp
cd data/raw/ghgrp
[ -f 2023_data_summary_spreadsheets.zip ] || curl -s -A "Mozilla/5.0" -O "https://www.epa.gov/system/files/other-files/2024-10/2023_data_summary_spreadsheets.zip"
echo "895349c8008b7962dba68659c8187cec6b340d68be84ccb3f0e7fb6037bf8345  2023_data_summary_spreadsheets.zip" | shasum -a 256 -c -
unzip -o -q 2023_data_summary_spreadsheets.zip -d summary
