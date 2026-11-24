"""Bake the seamless mineral-crust colour and tangent normal maps used at the southern cache."""
from pathlib import Path
import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
SIZE = 1024


def periodic_noise(rng, u, v, cells):
    grid = rng.random((cells, cells))
    x, y = u * cells, v * cells
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x-i, y-j
    a, b = a*a*(3-2*a), b*b*(3-2*b)
    def sample(dx, dy):
        return grid[(j+dy) % cells, (i+dx) % cells]
    return ((1-a)*sample(0, 0)+a*sample(1, 0))*(1-b) + ((1-a)*sample(0, 1)+a*sample(1, 1))*b


def bake():
    rng = np.random.default_rng(62411)
    v, u = (np.indices((SIZE, SIZE))+.5)/SIZE
    mottling = periodic_noise(rng, u, v, 5)
    band = periodic_noise(rng, u, v, 13)
    grit = periodic_noise(rng, u, v, 92)
    x = (u+.046*(periodic_noise(rng, u, v, 8)-.5)+.012*(grit-.5))*7
    y = (v+.047*(periodic_noise(rng, u, v, 7)-.5))*7
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    centers = rng.uniform(.16,.84,(7,7,2))
    nearest = np.full(u.shape, np.inf)
    second = nearest.copy()
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            center = centers[(j+dy)%7, (i+dx)%7]
            dist = np.hypot(i+dx+center[:,:,0]-x, j+dy+center[:,:,1]-y)
            second = np.minimum(second,np.maximum(nearest,dist))
            nearest = np.minimum(nearest,dist)
    edge = np.exp(-((second-nearest)/.105)**2)
    seam = np.exp(-((second-nearest)/.018)**2)
    salt = np.clip(.14+.64*mottling+.26*edge+.34*(band-.5),0,1)
    colour = np.array([119,80,57]) + salt[:,:,None]*np.array([100,127,132])
    grain = rng.normal(0,2.7,u.shape)
    colour += (grain+12*(grit-.5)-11*seam)[:,:,None]
    height = .46*edge-.25*seam+.75*mottling+.23*grit+.023*grain
    gx = (np.roll(height,-1,1)-np.roll(height,1,1))*.90
    gy = (np.roll(height,-1,0)-np.roll(height,1,0))*.90
    normal = np.stack((-gx,gy,np.ones_like(u)),axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    Image.fromarray(np.uint8(np.clip(colour,0,255))).save(ART/"BO_MineralCrust_Color.jpg",quality=94)
    chalk = np.array([189,176,151]) + (.44*grit+.56*band)[:,:,None]*np.array([41,44,51])
    chalk += grain[:,:,None]
    Image.fromarray(np.uint8(np.clip(chalk,0,255))).save(ART/"BO_MineralLip_Color.jpg",quality=92)
    Image.fromarray(np.uint8((normal*.5+.5)*255)).save(ART/"BO_MineralCrust_Normal.png")


if __name__ == "__main__":
    bake()
