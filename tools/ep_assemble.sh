#!/bin/sh
# Assemble an episode: rendered frames (480p PS2 look) -> 1080p, + mix.wav, + title card.
# sh tools/ep_assemble.sh episodes/ep01 RUINRUNNERS "EP 1  FINDERS" out_name
EP="$1"; TITLE="$2"; SUB="$3"; OUT="$4"
FONT="C\\:/Windows/Fonts/arialbd.ttf"
END=$(ls "$EP/renders/frames" | wc -l)
ffmpeg -y -loglevel error -framerate 24 -i "$EP/renders/frames/f_%04d.png" \
  -vf "scale=1920:1080:flags=bilinear,noise=alls=3:allf=t,format=yuv420p" -c:v libx264 -crf 18 -r 24 "$EP/renders/_body.mp4"
ffmpeg -y -loglevel error -f lavfi -i "color=c=black:s=1920x1080:d=4.5:r=24" \
  -vf "drawtext=fontfile='$FONT':text='$TITLE':fontcolor=white:fontsize=120:x=(w-text_w)/2:y=(h-text_h)/2-40:alpha='if(lt(t,0.6),0,if(lt(t,1.4),(t-0.6)/0.8,if(lt(t,3.8),1,max(0,(4.5-t)/0.7))))',drawtext=fontfile='$FONT':text='$SUB':fontcolor=0xC8A070:fontsize=44:x=(w-text_w)/2:y=(h/2)+70:alpha='if(lt(t,1.2),0,if(lt(t,2.0),(t-1.2)/0.8,if(lt(t,3.8),1,max(0,(4.5-t)/0.7))))',format=yuv420p" \
  -c:v libx264 -crf 18 "$EP/renders/_title.mp4"
printf "file '_body.mp4'\nfile '_title.mp4'\n" > "$EP/renders/_list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$EP/renders/_list.txt" -i "$EP/audio/mix.wav" \
  -map 0:v -map 1:a -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 192k -shortest "$EP/$OUT.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$EP/$OUT.mp4"
