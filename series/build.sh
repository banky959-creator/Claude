#!/bin/bash
# ./build.sh NN 'cover title'  -> out/CW-min-el-bedaya-NN.mp4 + cover
set -e; cd "$(dirname "$0")"; mkdir -p out; N=$1; E=ep$N
F=$(python3 -c "from $E import EP;print(round(EP.dur*30))"); H=$((F/2))
python3 $E.py render out/a$N.mp4 0 $H & P=$!; python3 $E.py render out/b$N.mp4 $H $F; wait $P
python3 mix.py $N; printf "file a$N.mp4\nfile b$N.mp4\n" > out/l$N.txt
ffmpeg -v error -y -f concat -i out/l$N.txt -i out/$N.wav -map 0:v -map 1:a -c:v copy -c:a aac -ar 48000 -b:a 256k -movflags +faststart -shortest out/CW-min-el-bedaya-$N.mp4
rm out/a$N.mp4 out/b$N.mp4 out/l$N.txt; python3 cover.py $N "$2"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of compact out/CW-min-el-bedaya-$N.mp4
