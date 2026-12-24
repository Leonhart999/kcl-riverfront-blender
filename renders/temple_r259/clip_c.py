from edit_b import encode,verify,ff,Path
encode("courts_c","Courts_R259c_preview.mp4",112)
Path("courts_preview_list.txt").write_text("file 'Temple_R259b.mp4'\nfile 'Courts_R259c_preview.mp4'\n",encoding='ascii')
ff("-f","concat","-safe",0,"-i","courts_preview_list.txt","-i","Temple_Flight.mp4","-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart","Temple_Flight_R259c_preview.mp4")
verify("Temple_Flight_R259c_preview.mp4",262)
