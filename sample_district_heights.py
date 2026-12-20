"""Run with python -I sample_ea.py <downloads> <output.npz>. No archive extraction."""
import io
from pathlib import Path
import sys
from zipfile import ZipFile
import zlib
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
import tifffile

root = Path(sys.argv[1])
# https://cdn.proj.org/uk_os_OSTN15_NTv2_OSGBtoETRS.tif
# Decode the two London offset blocks: TIFF predictor 3, separate float planes.
path = root / 'ostn15/shift.tif'
with tifffile.TiffFile(path) as tf:
    p = tf.pages[0]
    assert p.shape == (4,1441,661) and p.tilewidth == p.tilelength == 256 and p.predictor == 3
    def block(index):
        with path.open('rb') as src:
            src.seek(p.dataoffsets[index])
            raw = zlib.decompress(src.read(p.databytecounts[index]))
        diffs = np.frombuffer(raw, 'u1').reshape(256,1024)
        planes = np.cumsum(diffs, axis=1, dtype='u1').reshape(256,4,256)
        return planes.transpose(0,2,1).copy().view('>f4')[:,:,0].astype(float)
    shifts = [block(i) for i in (14,32)]


def bng(lon, lat):
    # Invert the UK OSGB36 -> ETRS89 horizontal shifts, then apply the
    # Ordnance Survey Airy 1830 National Grid transverse Mercator series.
    lo, la = lon, lat
    for _ in range(3):
        grid = [(61-la)*120-1024,(lo+9)*60-512]
        dy, dx = (map_coordinates(b, grid, order=1) / 3600 for b in shifts)
        lo, la = lon-dx, lat-dy
    f = np.radians(la)
    l = np.radians(lo+2)
    a,b,k = 6377563.396,6356256.909,0.9996012717
    n = (a-b)/(a+b)
    e2 = 1-(b/a)**2
    s,c,t = np.sin(f),np.cos(f),np.tan(f)
    nu = a*k/(1-e2*s*s)**0.5
    rho = a*k*(1-e2)/(1-e2*s*s)**1.5
    q = nu/rho - 1
    u,v = f-np.radians(49),f+np.radians(49)
    M = b*k*((1+n+1.25*n**2+1.25*n**3)*u - (3*n+3*n*n+21/8*n**3)*np.sin(u)*np.cos(v) + (15/8*n*n+15/8*n**3)*np.sin(2*u)*np.cos(2*v) - 35/24*n**3*np.sin(3*u)*np.cos(3*v))
    east = 400000+nu*c*l+nu/6*c**3*(1-t*t+q)*l**3+nu/120*c**5*(5-18*t*t+t**4+14*q-58*t*t*q)*l**5
    north = -100000+M+nu/2*s*c*l*l+nu/24*s*c**3*(5-t*t+9*q)*l**4+nu/720*s*c**5*(61-58*t*t+t**4)*l**6
    return east,north


west,east,south,north = -0.1303,-0.1086,51.5045,51.5147
c,s = np.cos(np.radians(23.73)),np.sin(np.radians(23.73))
e,n = np.meshgrid((np.array([west,east])+0.1163)*69448,(np.array([south,north])-51.5115)*111250)
def axis(a):
    return np.arange(np.floor(a.min()),np.ceil(a.max())+1)
x,y = axis(21.47+c*e+s*n),axis(80.15-s*e+c*n)
X,Y = x[None,:]-21.47,y[:,None]-80.15
lon,lat = (X*c-Y*s)/69448-0.1163,(X*s+Y*c)/111250+51.5115
inside = (lon>=west)&(lon<=east)&(lat>=south)&(lat<=north)
E,N = bng(lon[inside],lat[inside])
print('BNG bounds',E.min(),E.max(),N.min(),N.max(), 'samples',len(E))
assert E.min()>529000 and E.max()<532000 and N.min()>180000 and N.max()<183000


def sample(product):
    values = np.full(E.shape,np.nan,'f4')
    for tile,origin in [('TQ2580',525000),('TQ3080',530000)]:
        # https://environment.data.gov.uk/tiles/collections/survey/lidar_composite_{product}/2022/1/{tile}
        with ZipFile(root/f'{product}_{tile}/data.zip') as z:
            tif, = [m for m in z.infolist() if m.filename.endswith('.tif')]
            assert tif.file_size < 120000000
            with Image.open(io.BytesIO(z.read(tif))) as im:
                assert im.size == (5000,5000) and im.mode=='F'
                assert im.tag_v2[33922][3:5] == (origin,185000) and im.tag_v2[33550][:2] == (1,1)
                m = (E>=origin)&(E<origin+5000)
                values[m] = np.asarray(im)[np.floor(185000-N[m]).astype(int),np.floor(E[m]-origin).astype(int)]
    values[values < -1e5] = np.nan
    out = np.full(inside.shape,np.nan,'f4')
    out[inside] = values
    print(product, np.isfinite(values).sum(),np.nanpercentile(values,[0,10,50,90,100]))
    return out


ground,surface = sample('dtm'),sample('first_return_dsm')
print('Valid pairs',np.isfinite(surface-ground).sum(), 'of',inside.sum())
np.savez_compressed(sys.argv[2], x=x,y=y,ground=ground,surface=surface)
