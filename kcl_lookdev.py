"""After the Shower | King's Building, Strand / Victoria Embankment.

Blender 4.3+; a metre is one scene unit. No downloads, UVs, operators, handlers,
mesh edits or external dependencies. materials() is idempotent in a scene.
Use 'portland' for walls, 'stone' and 'trim' for individual blocks and carved
work, 'stock' for secondary courts, 'granite' for the Embankment, and 'iron'
and 'bronze' for its castings. No RGB image planes are used.

Historical anchors (material families, not sampled colour values):
https://historicengland.org.uk/listing/the-list/list-entry/1237041
https://historicengland.org.uk/listing/the-list/list-entry/1237712
Quadrangle: https://docs.planning.org.uk/20211015/115/R0UX4KRPFK900/3dfrgjfsxbzx619u.pdf#page=10
Weather, surface scales, colour values and cloud cover are artistic estimates.
V3: drier resin-bound Quad, reduced paving sheen, distinct southwest cloud break,
tide staining and wet-paint separation, plus optional foliage / bark materials.
"""
import math
import bpy

_REV = 'Rain.3'
_PREFIX = 'KCL | '
# Rotate the seamless Yorkstone bed about world Z, in degrees.
PAVING_BEARING = 0.0


def _rgba(c):
    """RGB triples in scene linear; socket links pass through untouched."""
    return (*c, 1.) if isinstance(c, (tuple, list)) and len(c) == 3 else c


class _G:
    """Small shader graph builder; arrange each graph in editable columns."""
    def __init__(self, owner):
        self.owner = owner
        owner.use_nodes = True
        self.tree = owner.node_tree
        self.tree.nodes.clear()
        self.geo = None

    def new(self, kind, name=''):
        n = self.tree.nodes.new('ShaderNode' + kind)
        n.label = name
        n.width = 184
        if name:
            n.name = name
        return n

    def plug(self, n, key, value):
        if value is None:
            return
        socket = n.inputs[key]
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = _rgba(value) if socket.type == 'RGBA' else value

    def node(self, kind, name, **inputs):
        n = self.new(kind, name)
        for k, v in inputs.items():
            self.plug(n, k.replace('_', ' '), v)
        return n

    def math(self, fn, x, y=None, label='', clamp=False):
        n = self.new('Math', label)
        n.operation = fn
        n.use_clamp = clamp
        self.plug(n, 0, x)
        self.plug(n, 1, y)
        return n.outputs[0]

    def vec(self, fn, x, y=None, label=''):
        n = self.new('VectorMath', label)
        n.operation = fn
        self.plug(n, 0, x)
        self.plug(n, 1, y)
        return n.outputs[1 if fn == 'DOT_PRODUCT' else 0]

    def remap(self, x, lo, hi, a, b, label='', smooth=False):
        n = self.new('MapRange', label)
        n.clamp = True
        if smooth:
            n.interpolation_type = 'SMOOTHSTEP'
        for k, v in enumerate([x, lo, hi, a, b]):
            self.plug(n, k, v)
        return n.outputs[0]

    def mix(self, f, a, b, label='', mode='MIX'):
        n = self.new('MixRGB', label)
        n.blend_type = mode
        for k, v in enumerate([f, a, b]):
            self.plug(n, k, v)
        return n.outputs[0]

    def tint(self, base, brightness, label=''):
        return self.mix(1., base, brightness, label, 'MULTIPLY')

    def noise(self, v, scale, detail=3., rough=.56, distort=.0, label=''):
        n = self.node('TexNoise', label, Vector=v, Scale=scale, Detail=detail,
                      Roughness=rough, Distortion=distort)
        return n.outputs['Fac']

    def bump(self, h, strength, distance, normal=None, label='', invert=False):
        n = self.node('Bump', label, Height=h, Strength=strength,
                      Distance=distance, Normal=normal)
        n.invert = invert
        return n.outputs['Normal']

    def pos(self):
        if self.geo is None:
            self.geo = self.new('NewGeometry', 'World coordinates | metres')
        return self.geo.outputs['Position']

    def jitter(self, a, b):
        n = self.node('ObjectInfo', 'Individual cast / pane')
        self.pos()
        islands = self.geo.outputs['Random Per Island']
        jitter = self.math('ADD', self.math('MULTIPLY',n.outputs['Random'],.27),
                           self.math('MULTIPLY',islands,.73), 'Per piece | joined batches')
        return self.remap(jitter, 0, 1, a, b)

    def wall_uv(self):
        p = self.pos()
        t = self.vec('CROSS_PRODUCT', (0, 0, 1), self.geo.outputs['True Normal'],
                     'Horizontal tangent to each wall')
        x = self.vec('DOT_PRODUCT', p, self.vec('NORMALIZE', t))
        z = self.node('SeparateXYZ', 'Elevation', Vector=p).outputs['Z']
        return self.node('CombineXYZ', 'Horizontal | height', X=x, Y=z).outputs[0]

    def bed(self, vector, dims, colors, mortar, gap, label, offset=.5):
        n = self.node('TexBrick', label, Vector=vector, Color1=colors[0],
                      Color2=colors[1], Mortar=mortar, Scale=1.,
                      Mortar_Size=gap / 2, Mortar_Smooth=.75, Bias=.0,
                      Brick_Width=dims[0], Row_Height=dims[1])
        n.offset_frequency = 2
        n.offset = offset
        n.squash = 1.
        return n.outputs['Color'], n.outputs['Fac']

    def finish(self, color, rough, normal=None, metallic=0., ior=1.48,
               coat=0., coat_rough=.12, emission=None, watts=0., transmission=0.):
        b = self.node('BsdfPrincipled', 'Surface | after rain', Base_Color=color,
                      Metallic=metallic, Roughness=rough, IOR=ior, Normal=normal,
                      Coat_Weight=coat, Coat_Roughness=coat_rough,
                      Coat_IOR=1.333, Coat_Normal=normal, Emission_Color=emission,
                      Emission_Strength=watts, Transmission_Weight=transmission)
        out = self.node('OutputMaterial', 'Cycles / Eevee', Surface=b.outputs[0])
        self.arrange(out)

    def arrange(self, root):
        # Place by longest outgoing dependency; stay consistent on reload.
        depth = {}
        def visit(n, d):
            if depth.get(n, -1) >= d:
                return
            depth[n] = d
            for socket in n.inputs:
                for link in socket.links:
                    visit(link.from_node, d+1)
        visit(root, 0)
        offsets = {}
        for n, d in depth.items():
            tall = n.type in {'BSDF_PRINCIPLED', 'TEX_BRICK', 'TEX_NOISE', 'TEX_VORONOI'}
            n.location = (510 - 255*d, -offsets.get(d, 0))
            offsets[d] = offsets.get(d, 0) + (810 if n.type == 'BSDF_PRINCIPLED' else
                                               510 if tall else 365)
            n.select = False


def _masonry(g, k, c):
    p = g.pos()
    brick = k in ('stock', 'redbrick')
    joint = None
    if k == 'portland':
        base, joint = g.bed(g.wall_uv(), (1.072, .411),
            ((.376,.341,.288), (.485,.453,.392)), (.154,.140,.122),
            .008, 'Portland ashlar | fine pointing')
    elif brick:
        colors = ((.202,.132,.067), (.331,.242,.137)) if k == 'stock' else (
                  (.105,.047,.032), (.277,.085,.047))
        base, joint = g.bed(g.wall_uv(), (.2286,.0762), colors, (.21,.19,.155),
                            .0095, 'Imperial brick | weathered lime bed')
    else:
        base = c
    # Different scales and distributions for continuous rain erosion, soot
    # deposited on sheltered undersides and fine capillary runnels.
    cloud = g.noise(p, .23, 4., .58, .17, 'Long stone tonality')
    base = g.tint(base, g.remap(cloud, .29, .71, .69, 1.135), 'Irregular local cleaning')
    vertical = g.vec('MULTIPLY', p, (4.6,4.6,.34), 'Vertical | wind-driven rain')
    drip = g.noise(vertical, 1., 3.3, .61, .21, 'Narrow leach lines')
    streaks = g.remap(drip, .485, .725, .0, .62, 'Rain tracks', True)
    patch = g.remap(cloud, .33, .66, 1., .20, 'Concentrate where stone is dark')
    streaks = g.math('MULTIPLY', streaks, patch)
    nz = g.node('SeparateXYZ', 'Undercut faces', Vector=g.geo.outputs['Normal']).outputs['Z']
    stain = g.math('ADD', streaks, g.remap(nz, -.93, -.1, .38, 0.), clamp=True)
    if k in ('portland', 'stock', 'redbrick'):
        ao = g.node('AmbientOcclusion','Sheltered carbon deposits',Distance=.265)
        ao.samples = 2
        recess = g.remap(ao.outputs['AO'],.18,1.,.295,0.,'Local undercutting')
        stain = g.math('ADD', stain, recess, clamp=True)
    base = g.mix(stain, base, (.056,.054,.048), 'Carbon crust | rain wash')
    if k == 'stone':
        base = _tide(g, base)
    grain = g.noise(p, 53. if brick else 88., 2.8, .61, label='Shell grit / pits')
    grain_tone = g.remap(grain, .285, .645, .735 if brick else .815, 1.05)
    base = g.tint(base, grain_tone, 'Open pores')
    base = g.tint(base, g.jitter(.918, 1.043), 'Quarry variation')
    n = g.bump(grain, .40 if brick else .28, .0028 if brick else .0017, label='Broken grain')
    if joint is not None:
        n = g.bump(joint, .71, .005 if brick else .0022, n, 'Recessed joints', True)
    roughness = g.remap(drip, .34, .715, .78, .50, 'Rain-darkened roughness')
    g.finish(base, roughness, n, ior=1.46)


def _ground(g, k, c):
    p = g.pos()
    joint = None
    if k in ('paving', 'setts'):
        a = math.radians(PAVING_BEARING)
        uv = g.node('VectorRotate', 'Align paving to street axis', Vector=p,
                    Axis=(0,0,1), Angle=a).outputs[0]
        if k == 'paving':
            c, joint = g.bed(uv, (.912,.611), ((.27,.245,.206), (.194,.18,.161)),
                             (.068,.062,.058), .008, 'Yorkstone | 3 by 2 ft')
        else:
            c, joint = g.bed(uv, (.222,.136), ((.139,.136,.127), (.083,.081,.084)),
                             (.029,.027,.024), .009, 'Worn granite setts')
    d = g.vec('MULTIPLY', p, (.72,1.3,.19), 'Runoff fall')
    puddles = g.noise(d, .385, 4.5, .53, .225, 'Uneven sub-base')
    local = g.noise(p, 3.93, 3.5, .62, .12, 'Patch repairs / tide margins')
    # Keep a thin wet sheen even beyond the wettest pools.
    film = g.math('ADD', puddles, g.math('MULTIPLY', local, .165))
    flags = k in ('paving','setts')
    wet = g.remap(film, .622 if flags else .594, .724 if flags else .687,
                  0., 1., 'Water fills the hollows', True)
    if k == 'puddle':
        wet = 1.
    paint = k in ('white', 'yellow')
    aggregate = g.noise(p, 83. if k == 'asphalt' else 64., 3, .67, label='Angular aggregate')
    if paint:
        chips = g.remap(aggregate, .295, .452, .83, 0., 'Paint spall', True)
        c = g.mix(chips, c, (.047,.052,.055))
    base = g.tint(c, g.remap(local, .32, .73, .79, 1.225), 'Coarse tonal variation')
    base = g.tint(base, g.remap(aggregate, .32, .68, .65, 1.35), 'Aggregate glints')
    base = g.tint(base, g.remap(wet, 0., 1., .90, .55), 'Wet diffuse absorption')
    rough = g.remap(wet, 0., 1., .589 if flags else .445,
                    .230 if flags else .085, 'Water-surface gloss')
    filmcoat = g.remap(wet, 0., 1., .045, .36 if flags else .78, 'Connected clear film')
    amount = g.remap(wet, 0., 1., .59 if k == 'asphalt' else .46, .135 if flags else .021, 'Fill gravel pores')
    n = g.bump(aggregate, amount, .0034, label='Packed chippings')
    n = g.bump(local, .27, .008, n, 'Shallow cambers')
    if joint is not None:
        n = g.bump(joint, g.remap(wet,0.,1.,.89,.34), .007, n, 'Recessed / wet joint', True)
    g.finish(base, rough, n, ior=1.37 if flags else 1.43, coat=filmcoat, coat_rough=rough)


def _river(g, c):
    p = g.pos()
    # Opaque silty water in depth. Three independent normal layers produce
    # long broken skyline reflections and a tighter wind comb on top.
    v1 = g.vec('MULTIPLY', p, (.61,1.81,.41), 'Long fetch')
    v2 = g.vec('MULTIPLY', p, (2.7,6.7,.21), 'Wind ripple')
    v3 = g.vec('MULTIPLY', p, (9.,5.,.65), 'Crossing launch wake')
    swell = g.noise(v1, .45, 3., .50, .38, 'Wind / tide interference')
    wave = g.noise(v2, .71, 2.25, .51, .24, 'Ripples')
    wake = g.noise(v3, 1.43, 2, .54, .18, 'Fine cross chop')
    glint = g.noise(p, .088, 3, .57, label='Silt / wind lanes')
    base = g.mix(glint, (.027,.038,.038), (.099,.086,.057), 'Green-grey tidal silt')
    n = g.bump(swell, .57, .132, label='Rolling water')
    n = g.bump(wave, .64, .032, n, 'Reflected skyline breakup')
    n = g.bump(wake, .40, .0075, n, 'Chop detail')
    g.finish(base, g.remap(glint, .29, .73, .090, .181), n, ior=1.333)


def _cast(g, k, c):
    p = g.pos()
    cast = g.noise(p, 4.7, 3.8, .59, .18, 'Old cast and repairs')
    salt = g.noise(p, 82, 2.3, .63, label='Salt speckle')
    m = g.math('ADD', cast, g.math('MULTIPLY', salt, .28))
    oxidized = k in ('bronze', 'copper', 'brass', 'lead')
    core = (.046,.112,.092) if oxidized else (.146,.057,.023)
    threshold = (.75, .855) if k != 'copper' else (.55, .76)
    pits = g.remap(m, *threshold, 0., .92, 'Verdigris' if oxidized else 'Paint loss and rust', True)
    col = g.mix(pits, c, core, 'Weathering')
    n = g.bump(salt, .24, .00128, label='Pitted finish')
    n = g.bump(pits, .50, .0011, n, 'Under-cut paint', True)
    metallic = .84 if oxidized else .28
    g.finish(col, g.remap(m,.48,.87,.28,.58), n,
             metallic=g.remap(pits,0.,1., metallic,.13), coat=.20)


def _pane(g, k, c):
    p = g.pos()
    # A dark backing behind a reflective exterior skin avoids transparent
    # views into unmodelled rooms. Clear skylights have their own shader.
    age = g.noise(p, 1.8, 2., .47, .075, 'Slight waviness')
    spots = g.noise(g.vec('MULTIPLY',p,(1.,1.,.32)), 92., 1.4, .52, label='Fine rain marks')
    n = g.bump(age, .47, .012, label='Crown glass')
    n = g.bump(spots, .055, .00065, n, 'Clinging film')
    rough = g.remap(spots, .41, .70, .061, .146, 'Scattered highlights')
    incident = g.jitter(.62, 1.31)
    backing = g.tint(c, incident, 'Rooms and blinds')
    if k == 'glass_lit':
        # Slow variation across rooms and occlusions in the backing, not
        # a luminous blank plane. Low frequencies keep it readable at distance.
        folds = g.noise(g.vec('MULTIPLY',p,(3.3,3.3,.28)),1.,2,.49,label='Linen folds')
        room = g.noise(p, .425, 1.7,.46,label='Indirect light inside')
        veil = g.remap(folds,.28,.695,.54,1.,'Through linen')
        light = g.math('MULTIPLY',g.remap(incident,.62,1.31,.216,.73),veil)
        light = g.math('MULTIPLY',light,g.remap(room,.29,.69,.335,1.38))
        g.finish(backing, rough, n, ior=1.52, metallic=.04, coat=.12,
                 emission=(.82,.48,.22), watts=light)
    elif k == 'glass_clear':
        g.finish(c, rough, n, ior=1.46, transmission=.88)
    else:
        g.finish(backing, rough, n, ior=1.52, metallic=.28, coat=.21)


def _tide(g, base):
    # Model datum: tidal sheet lies at +0.08 m, pavement near +3.35 m.
    p = g.pos()
    z = g.node('SeparateXYZ','Water datum', Vector=p).outputs['Z']
    rag = g.noise(p,2.3,3,.65,.23,'Uneven tidal deposits')
    z = g.math('ADD',z,g.math('MULTIPLY',rag,.51))
    wet = g.remap(z,.38,1.68,.72,0.,'Dark water mark',True)
    return g.mix(wet,base,(.024,.039,.017),'Damp moss at flood line')


def _plane(g, k, c):
    p = g.pos()
    if k == 'bark':
        uv = g.vec('MULTIPLY',p,(1.,1.,.56),'Elongate down bole')
        n = g.noise(uv,4.15,3,.55,.43,'Flaking bark')
        f = g.noise(uv,45.,2.2,.65,label='Bark fissures')
        c = g.mix(g.remap(n,.37,.41,.76,0.),c,(.043,.045,.032),'Old outer bark')
        c = g.mix(g.remap(n,.56,.608,0.,.82),c,(.312,.259,.177),'Younger patches')
        g.finish(g.tint(c, g.remap(f,.29,.62,.51,1.13)),.68,
                 g.bump(f,.42,.004,g.bump(n,.52,.026)))
        return
    # Designed for joined distant crowns; not a substitute for hero foliage.
    rough = g.noise(p,2.08,3.1,.565,.13,'Twigs and gaps')
    flecks = g.noise(p,9.4,2.1,.62,.18,'Leaf clusters')
    lump = g.math('ADD',g.math('MULTIPLY',rough,.46),g.math('MULTIPLY',flecks,.54))
    shaded = g.tint(c, g.remap(lump,.327,.663,.25,1.79),'Variable canopy')
    shaded = g.tint(shaded,g.jitter(.61,1.34),'Light and shade')
    facing = g.math('ABSOLUTE',g.vec('DOT_PRODUCT',g.geo.outputs['Normal'],
                                     g.geo.outputs['Incoming']))
    threshold = g.remap(facing, .04, .92, .545, .343, 'Break up edges')
    alpha = g.math('GREATER_THAN',lump,threshold,'Natural gaps')
    n = g.bump(flecks,.91,.201, label='Leaf normals')
    leaf = g.node('BsdfPrincipled','Leaves',Base_Color=shaded,Roughness=.64,
                  Normal=n, Alpha=alpha, IOR=1.36)
    out = g.node('OutputMaterial','Canopy',Surface=leaf.outputs[0])
    g.arrange(out)


def _granular(g, k, c):
    p = g.pos()
    direction = {'wood':(15.,6.,.28), 'slate':(1.,1.,3.7)}.get(k, (1.,1.,1.))
    grain = g.noise(g.vec('MULTIPLY', p, direction), 5.7, 3.8, .61, .29, 'Long grain')
    grit = g.noise(p, 109. if k == 'granite' else 62., 2.3, .65, label='Close grain')
    color = g.tint(c, g.remap(grain, .28, .72, .67, 1.11), 'Colour break')
    if k in ('granite','quay'):
        color = _tide(g, color)
        color = g.mix(g.remap(grit,.55,.73,0.,.47),color,(.452,.406,.353),'Feldspar')
        color = g.mix(g.remap(grit,.24,.44,.70,0.),color,(.021,.024,.022),'Mica')
    elif k in ('gravel','gravel_dark'):
        color = g.tint(color, g.remap(grit,.30,.69,.53,1.40), 'Cream aggregate')
        # Resin-bound aggregate drains rapidly, softer than pooled tarmac.
        damp = g.noise(p, .245, 3.5, .54, .19, 'Drainage')
        dark = g.remap(damp, .458, .676, .0, 1., 'Wet / dry differential', True)
        color = g.tint(color, g.remap(dark,0.,1.,1.0,.704), 'Damp stone')
        n = g.bump(grit, g.remap(dark,0.,1.,.47,.19), .0031, label='Bound aggregate')
        g.finish(color, g.remap(dark,0.,1.,.705,.393), n, ior=1.39, coat=.085, coat_rough=.405)
        return
    n = g.bump(grit, .40, .002, label='Microrelief')
    n = g.bump(grain, .20, .009, n, 'Tool marks')
    rough = g.remap(grain, .31, .69, .335, .614)
    g.finish(g.tint(color,g.jitter(.92,1.074)), rough, n, coat=.12)


_PALETTE = {
    'portland': ('King’s | Portland limestone courses', (.427,.393,.325)),
    'stone': ('Tool-cut limestone | individual blocks', (.386,.355,.304)),
    'trim': ('Cleaned limestone | carved work', (.510,.473,.397)),
    'sandstone': ('Honey sandstone | repair pieces', (.367,.263,.160)),
    'stock': ('London stock | inner courts', (.286,.188,.101)),
    'redbrick': ('Fired red brick | secondary ranges', (.198,.064,.043)),
    'granite': ('Embankment | flecked granite', (.186,.174,.157)),
    'slate': ('Wet Welsh slate', (.041,.052,.066)),
    'wood': ('Oil-stained oak', (.108,.055,.029)),
    'concrete': ('Weathered concrete', (.252,.243,.219)),
    'gravel': ('Quadrangle | resin-bound pale gravel', (.347,.297,.224)),
    'gravel_dark': ('Quadrangle | warm inset gravel', (.238,.194,.134)),
    'steel': ('Quadrangle | shot-peened stainless steel', (.354,.380,.401)),
    'paving': ('Rain | broad Yorkstone flags', (.254,.219,.177)),
    'setts': ('Rain | granite setts', (.127,.126,.121)),
    'asphalt': ('Rain | repaired asphalt', (.048,.051,.054)),
    'puddle': ('Rain | shallow standing water', (.053,.059,.060)),
    'yellow': ('Rain | worn yellow line', (.715,.436,.031)),
    'white': ('Rain | worn white crossing', (.653,.624,.548)),
    'iron': ('Cast iron | wet black enamel', (.014,.019,.021)),
    'bronze': ('Lion head | dark patinated bronze', (.186,.112,.041)),
    'brass': ('Lettering | aged brass', (.380,.238,.072)),
    'copper': ('Green copper | verdigris', (.113,.165,.137)),
    'lead': ('Lead flashing', (.117,.126,.139)),
    'glass': ('Sash | dark interior backing', (.013,.022,.027)),
    'glass_lit': ('Sash | warm occupied room', (.037,.028,.019)),
    'glass_clear': ('Rooflight | clear low-iron glass', (.69,.78,.78)),
    'water': ('Thames | tidal silt and chop', (.055,.064,.044)),
    'lamp': ('Dolphin lamp | opal globe', (.94,.787,.503)),
    'quay': ('Thames | algae and tidal line', (.144,.153,.136)),
    'bark': ('London plane | mottled bark', (.114,.076,.045)),
    'leaf': ('Plane | olive canopy', (.061,.095,.029)),
    'leaf_dark': ('Plane | shaded leaves', (.033,.061,.014)),
    'leaf_gold': ('Plane | ochre tips', (.213,.130,.025)),
    'navy': ('Quadrangle | waterproof navy canvas', (.013,.025,.055)),
}
_ALIASES = {
    'masonry':'stock', 'brick':'stock', 'stock_brick':'stock', 'red_brick':'redbrick',
    'limestone':'portland', 'ashlar':'portland', 'soot_stone':'stone', 'cornice':'trim',
    'thames':'water', 'river':'water', 'ground':'paving', 'pavement':'paving',
    'road':'asphalt', 'kerb':'granite', 'metal':'iron', 'cast_iron':'iron',
    'railing':'iron', 'window':'glass', 'lit':'glass_lit', 'roof':'slate',
    'timber':'wood', 'quad':'gravel', 'globe':'lamp', 'cobble':'setts',
    'paint':'white', 'inlay':'steel', 'stainless':'steel', 'gunmetal':'iron', 'rooflight':'glass_clear',
}


def materials():
    """Return a dictionary of shared node materials; no object selection or active editor needed."""
    result = {}
    for k, (title,c) in _PALETTE.items():
        name = _PREFIX + title
        m = bpy.data.materials.get(name)
        if m and m.get('KCL_look') == _REV:
            result[k] = m
            continue
        m = bpy.data.materials.new(name)
        m.diffuse_color = _rgba(c)
        g = _G(m)
        if k in ('portland','trim','stone','sandstone','stock','redbrick'):
            _masonry(g, k, c)
        elif k in ('asphalt','paving','puddle','setts','yellow','white'):
            _ground(g, k, c)
        elif k in ('iron','brass','bronze','lead','copper'):
            _cast(g, k, c)
        elif k.startswith('glass'):
            _pane(g, k, c)
        elif k == 'water':
            _river(g, c)
        elif k == 'steel':
            grit = g.noise(g.pos(),155.,1.8,.55,label='Shot peening')
            n = g.bump(grit,.15,.00042,label='Fine grain')
            g.finish(c, g.remap(grit,.25,.75,.26,.43), n, metallic=.89)
        elif k in ('bark','leaf','leaf_dark','leaf_gold'):
            _plane(g,k,c)
        elif k == 'lamp':
            g.finish(c, .305, emission=(1.,.593,.241), watts=3.65)
        else:
            _granular(g, k, c)
        m['KCL_look'] = _REV
        m['KCL_key'] = k
        result[k] = m
    result.update({a: result[k] for a,k in _ALIASES.items()})
    return result


def atmosphere(scene=None, exposure=0., sun=True, strength=1.0):
    """Cool stratus sky, fading to a brighter horizon. No external HDR, no world volume.

    Returns the World. Set sun=False if using a separate key light. The diffuse
    sun is an artistic break in thin cloud, not an ephemeris. This does not set
    a render engine or overwrite the compositor. The world enables a mist pass
    for optional grading in the compositor, with 50% haze near 575 m.
    """
    from mathutils import Vector
    scene = scene or bpy.context.scene
    wname = _PREFIX + 'December | stratiform sky'
    w = bpy.data.worlds.get(wname)
    if not w or 'KCL_look' not in w:
        w = bpy.data.worlds.new(wname)
    w['KCL_look'] = _REV
    scene.world = w
    g = _G(w)
    sky = g.new('TexCoord', 'Infinite skydome').outputs['Generated']
    h = g.node('SeparateXYZ', 'Horizon', Vector=sky).outputs['Z']
    layer = g.vec('MULTIPLY', sky, (1.05,1.47,2.05), 'Long cloud banks')
    cloud = g.noise(layer, 2.3, 5.1, .57, .19, 'Nimbostratus')
    churn = g.noise(layer, 11., 3., .59, .11, 'Scud')
    bodies = g.math('ADD', cloud, g.math('MULTIPLY', churn, .268))
    density = g.remap(bodies, .452,.777, .00,1., 'Optical depth', True)
    top = g.mix(density, (.226,.301,.417), (1.40,1.525,1.697), 'Broken grey-blue ceiling')
    # The same cloud field is visible in windows, the wet flags and the river.
    key = Vector((-.570,-.323,.791)).normalized()
    dot = g.vec('DOT_PRODUCT', sky, tuple(key), 'Low western opening')
    halo = g.remap(dot,.616,.997,0.,.801,'Diffuse break in cloud',True)
    top = g.mix(halo,top,(1.21,1.126,.985),'Cool canopy / warmer west','ADD')
    bank = g.remap(h,.015,.304,.78,0.,'Fade to horizon',True)
    horizon = g.mix(density,(.847,.932,1.033),(1.453,1.526,1.650),'Silver lining')
    top = g.mix(bank,top,horizon,'Low silvery light')
    blend = g.remap(h,-.125,.009,0.,1.,'Lower hemisphere',True)
    sky_col = g.mix(blend, (.074,.084,.113), top, 'Reflected city bounce')
    bg = g.node('Background','Soft ambient fill', Color=sky_col, Strength=.833*strength)
    out = g.node('OutputWorld','Sky',Surface=bg.outputs[0])
    g.arrange(out)
    if hasattr(w, 'cycles'):
        # No pin-point emitters in this sky; 512px MIS is ample.
        w.cycles.sampling_method = 'MANUAL'
        w.cycles.sample_map_resolution = 512
    w.mist_settings.start = 25.
    w.mist_settings.depth = 1100.
    w.mist_settings.falloff = 'LINEAR'
    for vl in scene.view_layers:
        vl.use_pass_mist = True
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except (TypeError, ValueError):
        pass
    scene.view_settings.exposure = exposure
    lname = _PREFIX + 'SW | broad cloud opening'
    obj = scene.objects.get(lname)
    if obj and not obj.get('KCL_key'):
        obj = None
    if sun:
        if not obj:
            data = bpy.data.lights.new(lname, 'SUN')
            obj = bpy.data.objects.new(lname, data)
            scene.collection.objects.link(obj)
        obj['KCL_key'] = True
        obj.hide_render = False
        obj.data.energy = 1.625 * strength
        obj.data.angle = math.radians(21.)
        obj.data.color = (1.,.883,.727)
        obj.rotation_euler = (-key).to_track_quat('-Z','Y').to_euler()
        obj.location = key * 50.
    elif obj:
        obj.hide_render = True
    return w
