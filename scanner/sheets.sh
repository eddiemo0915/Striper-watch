#!/bin/bash
# Usage: sheets.sh <framesDir>  -> writes <framesDir>/up/<id>.jpg (640px stills) and <framesDir>/sheet_NN.jpg (2x2 labelled contact sheets)
cd "$1" || exit 1; mkdir -p up; rm -f sheet_*.jpg grp_*
for f in *.jpg; do ffmpeg -y -loglevel error -i "$f" -vf scale=640:-2 -q:v 5 "up/$f"; done
ls *.jpg | sed 's/.jpg//' > ids.txt; split -l 4 -d ids.txt grp_
for g in grp_*; do args=""; f=""; ins=""; n=0
  for id in $(cat $g); do args="$args -i $id.jpg"; f="$f[$n:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,drawtext=text='$id':x=10:y=10:fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.6[v$n];"; ins="$ins[v$n]"; n=$((n+1)); done
  case $n in 4) L="0_0|960_0|0_540|960_540";; 3) L="0_0|960_0|0_540";; 2) L="0_0|960_0";; esac
  if [ $n -gt 1 ]; then ffmpeg -y -loglevel error $args -filter_complex "$f${ins}xstack=inputs=$n:layout=$L[o]" -map "[o]" -q:v 3 sheet_${g#grp_}.jpg
  else ffmpeg -y -loglevel error $args -filter_complex "${f%;}" -map "[v0]" -q:v 3 sheet_${g#grp_}.jpg; fi
done; ls sheet_*.jpg
