"""Offline technical verification of actual #23765 6-second encoded weather MP4.
Uses Python standard library and an existing FFmpeg/ffprobe pair; no dependencies
or network, no writes to delivered media or scene. Output directory must be fresh.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,struct,re,zlib,statistics,os
P=argparse.ArgumentParser()
P.add_argument("--mp4",type=Path,required=True)
P.add_argument("--ffmpeg",type=Path,required=True)
P.add_argument("--out",type=Path,required=True)
P.add_argument("--images",type=Path,nargs="+",required=True)
a=P.parse_args()
W,H=1280,720;N=W*H*3;COUNT=180
assert 2<=len(a.images)<=5
assert all(p.is_file() for p in (a.mp4,a.ffmpeg,*a.images))
ffprobe=a.ffmpeg.with_name("ffprobe.exe" if a.ffmpeg.suffix==".exe" else "ffprobe")
assert ffprobe.is_file()
assert not a.out.exists()
a.out.mkdir(parents=True)
def sha_bytes(x):return hashlib.sha256(x).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())
before={p.name:sha(p) for p in [a.mp4,*a.images]}
def png_shape(path):
    raw=path.read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n'
    i=8;types=[];dims=None
    while i<len(raw):
        n,t=struct.unpack_from(">I4s",raw,i);q=raw[i+8:i+8+n];assert i+12+n<=len(raw)
        assert zlib.crc32(t+q)&0xffffffff==struct.unpack_from(">I",raw,i+8+n)[0]
        types.append(t.decode("ascii"))
        if t==b'IHDR':dims=struct.unpack_from(">II",q)
        i+=12+n
    assert i==len(raw) and types[-1]=='IEND' and dims==(W,H)
    assert not any(t in ('tEXt','zTXt','iTXt','eXIf','tIME') for t in types),"unexpected private-capable PNG metadata"
    return list(dims),sorted(set(types))
shots={}
for p in a.images:
    match=re.search(r"(\d{1,4})$",p.stem)
    assert match, "keyframe filename must end with actual Blender frame integer"
    f=int(match.group(1));assert 1<=f<=COUNT and f-1 not in shots,"each key PNG must correspond to actual encoded Blender frame 1..180"
    shots[f-1]=p

# Inspect actual ISO BMFF structure, including self-contained media data references.
# Results record categories and counts only, never matched strings or host names.
def movie_privacy(path):
    data=path.read_bytes();tree=[];metadata=[];media_refs=[]
    def boxes(lo,hi,prefix=()):
        i=lo
        while i+8<=hi:
            n,t=struct.unpack_from(">I4s",data,i);h=8
            if n==1:n=struct.unpack_from(">Q",data,i+8)[0];h=16
            elif n==0:n=hi-i
            assert n>=h and i+n<=hi
            l,r=i+h,i+n;name=t.decode('latin1');loc=prefix+(name,)
            tree.append('/'.join(loc));i+=n
            if t in (b"moov",b"trak",b"mdia",b"minf",b"stbl",b"udta",b"ilst",b"dinf",b"edts",b"meta"):
                boxes(l+4 if t==b"meta" else l,r,loc)
            elif t==b"dref":
                assert data[l:l+4]==b'\0\0\0\0';count=struct.unpack_from(">I",data,l+4)[0]
                j=l+8;entries=[]
                while j<r:
                    size,kind=struct.unpack_from(">I4s",data,j);assert size>=12 and j+size<=r
                    # MP4 self-contained URL flag means no location field.
                    self_contained=kind==b'url ' and data[j+8:j+size]==b'\0\0\0\x01'
                    entries.append(self_contained);j+=size
                assert count==len(entries) and all(entries) and entries, "external or malformed media data references"
                media_refs.extend(entries)
            elif t!=b"mdat":
                metadata.append(data[l:r])
        assert i==hi
    boxes(0,len(data));assert media_refs
    pats={
        "absolute_user_location":(rb"(?i)(?:[a-z]:[/\\]+users[/\\]+|file:///c:/users/|/ho"+rb"me/[a-zA-Z0-9_.-]+/)"),
        "credential_shape":rb"(?i)cph_[a-z0-9]{20,}|(?:gh[pousr]_[a-z0-9]{30,})|\bsk-[a-z0-9_-]{25,}|-----BEGIN [A-Z ]*PRIVATE KEY-----",
        "contact_email":rb"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b"
    }
    known=[v for v in (os.environ.get("USERNAME"),os.environ.get("COMPUTERNAME"),os.environ.get("USERDOMAIN")) if v and len(v)>=5]
    host_patterns=[re.escape(v.encode(enc)) for v in set(known) for enc in ('utf-8','utf-16le')]
    pats.update({"current_host_or_user":b'(?i)(?:'+b'|'.join(host_patterns)+b')' if host_patterns else rb'(?!x)x'})
    def hit(raw,k):return len(list(re.finditer(pats[k],raw)))
    structural={k:sum(hit(x,k) for x in metadata) for k in pats}
    full_bytes={k:hit(data,k) for k in pats}
    assert not any(structural.values()),"metadata contains private-marker pattern"
    assert not any(full_bytes[k] for k in ("absolute_user_location","credential_shape","current_host_or_user")),"container raw bytes contain host/path/credential pattern"
    # Encoded compressed picture data may contain coincidental generic email-shaped random bytes;
    # actual non-media metadata separately checked and no matched bytes are recorded.
    return {"status":"PASS","metadata_category_counts":structural,"complete_file_raw_shape_counts":full_bytes,"self_contained_media_data_refs":len(media_refs),"atom_paths":sorted(set(tree)),"note":"Actual MP4 metadata and raw byte shape checks; does not emit any matched personal or host value. Compressed payload random shapes are not automatically metadata."}
privacy=movie_privacy(a.mp4)

meta=json.loads(subprocess.check_output([str(ffprobe),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(a.mp4)]))
v=[s for s in meta["streams"] if s["codec_type"]=="video"]
au=[s for s in meta["streams"] if s["codec_type"]=="audio"]
assert len(v)==1 and len(au)==0
v=v[0]
assert v["codec_name"]=="h264" and (v["width"],v["height"])==(W,H)
assert v["avg_frame_rate"]=="30/1" and int(v["nb_read_frames"])==COUNT
assert abs(float(meta["format"]["duration"])-6.0)<.01
def exact_read(f,n):
    parts=[];n0=n
    while n:
        b=f.read(n)
        if not b:break
        parts.append(b);n-=len(b)
    data=b''.join(parts);assert len(data)==n0
    return data
def mae(x,y):
    assert len(x)==len(y)
    return sum(abs(i-j) for i,j in zip(x,y))/len(x)
def sample(raw,step):
    # Deterministic every nth pixel in both axes, with all three channels, no interpolation.
    nwidth=W//step;nheight=H//step;q=bytearray(nwidth*nheight*3)
    stride=W*3;o=0
    for y in range(0,H,step):
        line=raw[y*stride:(y+1)*stride];k=nwidth*3
        q[o:o+k:3]=line[0::step*3];q[o+1:o+k:3]=line[1::step*3];q[o+2:o+k:3]=line[2::step*3]
        o+=k
    return bytes(q)
def png_write(path,w,h,rgb):
    assert len(rgb)==w*h*3
    def ch(t,p):return struct.pack(">I",len(p))+t+p+struct.pack(">I",zlib.crc32(t+p)&0xffffffff)
    filtered=b''.join(b'\0'+rgb[y*w*3:(y+1)*w*3] for y in range(h))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(filtered,6))+ch(b'IEND',b''))
def contact(name,frames,indices,cols=3):
    # 640x360 exact nearest-sampled frames in ordered grid; mapping emitted to JSON.
    tw,th=640,360;rows=(len(indices)+cols-1)//cols;gap=8
    sw=cols*tw+(cols+1)*gap;sh=rows*th+(rows+1)*gap
    grid=bytearray(b'\x12\x21\x2b'*(sw*sh))
    for i,k in enumerate(indices):
        x=gap+(i%cols)*(tw+gap);y=gap+(i//cols)*(th+gap);pixels=frames[k]
        for dy in range(th):
            dst=((y+dy)*sw+x)*3;grid[dst:dst+tw*3]=pixels[dy*tw*3:(dy+1)*tw*3]
    png_write(a.out/name,sw,sh,bytes(grid))
ticks=[0,22,45,67,90,112,135,157,179]
check_indices=set(ticks)|set(shots)
decoded={};video_contact={};hashes=[];dist=[];prior_small=None;first_small=None
command=[str(a.ffmpeg),"-hide_banner","-loglevel","error","-xerror","-err_detect","explode","-i",str(a.mp4),"-map","0:v:0","-pix_fmt","rgb24","-f","rawvideo","-"]
with subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
    for i in range(COUNT):
        raw=exact_read(p.stdout,N);h=sha_bytes(raw);hashes.append(h)
        small=sample(raw,4)
        if first_small is None:first_small=small
        if prior_small is not None:dist.append(mae(prior_small,small))
        prior_small=small
        if i in check_indices:
            video_contact[i]=sample(raw,2)
            if i in shots:decoded[i]=raw
    assert not p.stdout.read(1),"unexpected extra decoded frame"
    error=p.stderr.read().decode("utf-8","replace")
    assert p.wait()==0 and not error.strip(),"decoder errors"
assert len(hashes)==COUNT and all(x!=y for x,y in zip(hashes,hashes[1:])),"adjacent full-resolution decoded hashes must differ"
assert len(dist)==COUNT-1 and all(x>.01 for x in dist),"all adjacent frames should have visible sampled difference"
contact("decoded-video-sequence.png",video_contact,ticks,3)
pngs=[];key_contact={}
for f,path in sorted(shots.items()):
    dims,chunks=png_shape(path)
    cmd=[str(a.ffmpeg),"-hide_banner","-loglevel","error","-xerror","-err_detect","explode","-i",str(path),"-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"]
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    assert proc.returncode==0 and not proc.stderr.strip() and len(proc.stdout)==N
    pic=proc.stdout;diff=mae(pic,decoded[f]);key_contact[f]=sample(pic,2)
    assert diff<10.0,("corresponding keyframe exceeds RGB MAE 10/255",f+1,diff)
    pngs.append({"file":path.name,"blender_frame":f+1,"video_frame_zero_based":f,"dimensions":dims,"sha256":sha(path),"source_rgb_sha256":sha_bytes(pic),"video_rgb_sha256":hashes[f],"corresponding_full_resolution_rgb_mae_0_to_255":round(diff,6),"threshold":10,"png_chunk_types":chunks})
contact("actual-key-image-sheet.png",key_contact,sorted(shots),2)
after={p.name:sha(p) for p in [a.mp4,*a.images]};assert before==after
result={"status":"PASS","official_acceptance":"NOT_VERIFIED","scope":"Local actual independent technical media verification; visually inspect actual contact sheets separately. Not platform or customer approval.",
"mp4":{"file":a.mp4.name,"sha256":sha(a.mp4),"bytes":a.mp4.stat().st_size,"codec":v["codec_name"],"width":W,"height":H,"actual_fps":v["avg_frame_rate"],"duration_seconds":float(meta["format"]["duration"]),"ffprobe_frames":int(v["nb_read_frames"]),"ffmpeg_full_resolution_rgb_decoded_frames":len(hashes),"audio_streams":len(au),"decode_errors":0},
"motion":{"full_rgb_sha_distinct_adjacent_pairs":sum(x!=y for x,y in zip(hashes,hashes[1:])),"total_adjacent_pairs":COUNT-1,"sampled_rgb_pair_mae_gt_0_01":sum(x>.01 for x in dist),"min_sampled_rgb_mae":round(min(dist),6),"median_sampled_rgb_mae":round(statistics.median(dist),6),"max_sampled_rgb_mae":round(max(dist),6),"first_vs_last_display_frame_sample_mae":round(mae(first_small,prior_small),6),"sample_method":"320x180 all RGB channels, every fourth row and pixel in each dimension; full-resolution SHA verifies each actual adjacent frame differs. Frame181 is closure source, not encoded."},
"decoded_rgb_sha256_by_frame":hashes,"encoded_contact_sheet_frames_zero_based":ticks,"keyframe_contact_sheet_frames_zero_based":sorted(shots),"keyframes":pngs,
"binary_metadata_privacy":privacy,"unchanged_inputs":True,"contact_sheets":[{"file":n,"sha256":sha(a.out/n)} for n in ("decoded-video-sequence.png","actual-key-image-sheet.png")]}
(a.out/"technical-media-proof.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print("MEDIA_PASS H264 1280x720 30fps 180/180 fully decoded, 179 distinct adjacent, 0 audio, 0 decode errors")
print("SCREENSHOT_MATCH_PASS",len(pngs),"/",len(pngs),"full-resolution RGB MAE <10/255")
print(json.dumps({"mp4":result["mp4"],"motion":result["motion"],"keyframes":pngs},ensure_ascii=False))

