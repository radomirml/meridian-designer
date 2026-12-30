"""Shared validation and compact update generator for Meridian."""
import base64
import hashlib
import io
import json
import math
from urllib.parse import urlsplit
from types import SimpleNamespace
from copy import deepcopy
import re
from xml.etree import ElementTree as ET

# Only these originals are shared with the public Designer and every watch.
BUNDLED_BACKGROUNDS = ('contours','alpine','aperture','star_map','blossom','waves',
                       'maple','frost','circuit','isometric','orbit','signal')

# SHA-256 of the data URLs in the original revision 7/8 exports. Only
# exact matches can be replaced with a bundled key without losing an upload.
LEGACY_ART = {
    'contours': 'c93c7c68c93859e3825c046db2ea5e53a5cfeca4a551c2bffe7db76e2d59111e',
    'alpine': 'ccf1e23726576413a7f48cf3ff0c34a3862893e053a61c6c2db8e9897721ada4',
    'aperture': '14533f4e25a9c570fc21e36167fb703737832191b3de21c2b56cb791b32b5d06',
    'star_map': 'b7d838adbfe0d3598f55d3de58decc8ac3f3ccd3d1115198085570e0846bd720',
    'blossom': '271c2be0277aa1dec723849e58f3a082f7947f0f17811816f661d8410311fa48',
    'waves': 'a2e2ce5fb7d3f9e4872c96f6794f50272b14200c8a4be5d743687866499ea183',
    'maple': '46684f38bd3db05a6132ae69c30dcce46a3cdd7b61d7bc5298678710ba7a266b',
    'frost': '322cd470434a63969d81f2c3cb5a4c5371e571734cc9c9c8ce02e3602470900c',
    'circuit': 'b40520301d7941b7bc454808a2c095a078f297d53b58220252dcdbad4fe6a534',
    'isometric': '913e0272ebc84bb8068aa081a4909bd821a876578325d358bd018bd6929e34b5',
    'orbit': '758e6d9e0c1176ab52633cd587ab00670af854f3eb899a5ebac7abb875331143',
    'signal': '0d87f5026350e72b1ac0d07cc9f3d6a82ccde0ad45f65807cd26f389aa27ea78',
}

# Shared dial coordinates in fractions of the radius, relative to the hub.
slots = {
    'top': (0,-.46), 'bottom': (0,.46), 'bottomArt': (0,.41),
    'topLeft': (-.135,-.46), 'topRight': (.14,-.46),
    'leftTopPair': (-.375,-.44), 'rightTopPair': (.375,-.44),
    'left': (-.53,0), 'right': (.465,0),
    'rightCenter': (.385,0), 'rightArt': (.44,.09),
}
for side, sign in [('left',-1), ('right',1)]:
    for row, x, y in [('Top',.36,-.55), ('Upper',.39,-.33), ('Above',.43,-.13),
                      ('Below',.43,.15), ('Lower',.43,.36), ('Bottom',.35,.55)]:
        slots[side+row] = (sign*x,y)
standard = {'weather','temperature','windDirection','windArrow','windCompass','windSpeed','date','steps',
            'weatherTemp','hourlyForecast','windSpeedArrow','windSpeedOutline','windSpeedCompass',
            'heartRate','notifications','battery','nextSun','sunrise','sunset',
            'digitalTime','lightPhase','nextLight','lightRemaining','goldenWindow',
            'sunElevation','sunAzimuth','untilSunset','photoLight','photoCountdown',
            'batteryBar','stepsBar','dayBar'}
# Glyph in MeridianIcons, designer label and preview value.
metrics = {
    'calories': ['C','Calories','1760'], 'floors': ['F','Floors climbed','12'],
    'distance': ['K','Distance','6.2 km'], 'stepGoal': ['G','Step goal','10000'],
    'activeMinutes': ['A','Intensity minutes','32m'], 'recovery': ['R','Recovery time','8h'],
    'stress': ['T','Stress','26'], 'respiration': ['L','Respiration','14'],
    'humidity': ['I','Humidity','62%'], 'rainChance': ['P','Precipitation chance','20%'],
    'uvIndex': ['V','UV index','3.5'], 'feelsLike': ['E','Feels like','16°'],
    'pressure': ['Q','Weather pressure','1016']
}
standard.update(metrics)

# The order here defines the three optional arrays in settings[3]. Enum values
# go on the wire as indices. Integer triples are minimum, maximum and default.
dial_schema = {
    'clock': {
        'mode': ['auto','digital','hybrid','analog'],
        'arrangement': ['horizontal','stacked'],
        'font': ['classic','bold','sport','outline'],
        'size': ['small','medium','large','xl'],
        'seconds': ['hidden','small','full'],
        'format': ['watch','12h','24h'],
        'markers': ['auto','hidden','classic','24h','24hLabels'],
        'hourColor': None, 'minuteColor': None, 'separatorColor': None,
    },
    'sunRing': {
        'mode': ['off','daylight','photography','astronomical'],
        'radius': [70,95,92], 'width': [3,16,10], 'indicator': ['dot','line','off'],
        'day': '#FFE79A', 'gold': '#FF9D37', 'blue': '#46B7FF',
        'civil': '#EE6340', 'nautical': '#5364AD', 'astro': '#383665', 'night': '#253047',
        'pointer': None,
    },
    'bars': {'thickness': [2,14,5], 'segments': [1,20,1], 'color': None, 'track': None},
}


def dial_options(profile, fields):
    if not any(k in profile for k in dial_schema):
        return []
    groups = []
    for key, schema in dial_schema.items():
        if key not in profile:
            groups.append(None)
            continue
        options = profile[key]
        if not isinstance(options,dict) or set(options)-set(schema):
            raise SystemExit(f'Invalid {key} settings')
        row = []
        for prop, spec in schema.items():
            error = f'Invalid {key}.{prop}'
            if isinstance(spec,list) and isinstance(spec[0],str):
                value = options.get(prop,spec[0])
                if value not in spec:
                    raise SystemExit(error)
                row.append(spec.index(value))
            elif isinstance(spec,list):
                value = options.get(prop,spec[2])
                if type(value) is not int or not spec[0] <= value <= spec[1]:
                    raise SystemExit(error)
                row.append(value)
            elif prop not in options and spec is None:
                row.append(None)
            else:
                value = options.get(prop,spec)
                if not isinstance(value,str) or not re.fullmatch('#[0-9a-fA-F]{6}',value):
                    raise SystemExit(error)
                row.append(int(value[1:],16))
        groups.append(row)
    mode = profile.get('clock',{}).get('mode','auto')
    digits = any(f[0]=='digitalTime' for f in fields)
    if mode != 'auto' and digits != (mode != 'analog'):
        raise SystemExit('Clock mode and digital time field disagree')
    return [groups]


# Older exports have no style library. Preserve the three original dial colors.
fallback_styles = [
    {'name':'Black','background':'#000000'},
    {'name':'Graphite','background':'#292931'},
    {'name':'Cream','background':'#EDDFC9'},
]

def compile_styles(options, assets):
    library = options.get('styles',fallback_styles)
    if not isinstance(library,list) or not 1 <= len(library) <= 6:
        raise SystemExit('Expected 1 to 6 watch styles')
    rows, names = [], []
    for item in library:
        if not isinstance(item,dict) or set(item)-{'name','background','image','markers','hands',
                                                   'markerColor','handColor','secondsColor'}:
            raise SystemExit('Invalid watch style')
        name = item.get('name')
        markers, hands = item.get('markers','baton'), item.get('hands','skeleton')
        image = item.get('image')
        if (not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 +-]{0,23}',name)
            or name in names or markers not in ('baton','slim','dots')
            or hands not in ('skeleton','solid','needle')
            or ('image' in item and (not isinstance(image,str) or image not in assets))):
            raise SystemExit(f'Invalid or duplicate watch style: {name}')
        colors = []
        for field in ('background','markerColor','handColor','secondsColor'):
            if field not in item and field!='background':
                colors.append(None)
                continue
            value = item.get(field)
            if not isinstance(value,str) or not re.fullmatch('#[0-9a-fA-F]{6}',value):
                raise SystemExit(f'{name}: invalid {field}')
            colors.append(int(value[1:],16))
        names.append(name)
        rows.append([name,*colors,markers,hands,image])
    default = options.get('defaultStyle',names[0])
    if default not in names:
        raise SystemExit('Unknown defaultStyle')
    return rows, names, names.index(default)

def compile_config(config, root):
    profiles = deepcopy(config)
    elements = standard.copy()
    options = profiles if isinstance(profiles, dict) else {'profiles': profiles}
    profiles = options.get('profiles')
    hold = options.get('centerHold', 'picker')
    url = options.get('updateUrl')
    revision = options.get('revision',1)
    if type(revision) != int or not 1 <= revision <= 2147483647:
        raise SystemExit('revision must be a positive 32-bit integer')
    if set(options)-{'profiles','centerHold','updateUrl','artwork','backgrounds','revision','favorites','styles','defaultStyle'}:
        raise SystemExit('Unknown configuration option')
    if url is not None:
        try:
            address = urlsplit(url)
            valid = (isinstance(url, str) and address.scheme == 'https' and address.hostname
                     and address.username is None and '#' not in url and address.port != 0
                     and not re.search(r'[\s\\"]', url))
        except (ValueError, TypeError, AttributeError):
            valid = False
        if not valid:
            raise SystemExit('updateUrl must be an HTTPS URL without credentials or fragment')
    if hold not in ('picker', 'next', 'disabled'):
        raise SystemExit('Invalid centerHold')
    if not isinstance(profiles, list) or not profiles or len(profiles)>32:
        raise SystemExit('Expected 1 to 32 profiles')
    assets = {}
    images = ET.Element('resources')
    # These originals ship in every PRG. The update only needs their keys.
    bundled = {}
    for key in BUNDLED_BACKGROUNDS:
        png = root/'resources/backgrounds'/f'{key}.png'
        if not png.is_file():
            raise SystemExit(f'Missing bundled background: {png.name}')
        bundled[key] = 'data:image/png;base64,' + base64.b64encode(png.read_bytes()).decode('ascii')
        assets[key] = 'Art_' + key
        ET.SubElement(images, 'bitmap', id=assets[key], filename='backgrounds/'+png.name, packingFormat='png')
    for png in sorted((root/'resources/artwork').glob('*.png')):
        if png.stem in elements or png.stem in assets or not re.fullmatch('[a-z][a-z0-9_]*', png.stem):
            raise SystemExit(f'Invalid or reserved artwork name: {png.name}')
        assets[png.stem] = 'Art_' + png.stem
        ET.SubElement(images, 'bitmap', id=assets[png.stem], filename='artwork/'+png.name)
    # Source exports carry PNG data URLs. Compile the original PNG locally and
    # publish one immutable palette bitmap per distinct source PNG.
    pictures = {}
    costs = {}

    def inline_image(name, uri, include):
        prefix = 'data:image/png;base64,'
        if (not isinstance(uri,str) or not uri.startswith(prefix) or len(uri)>1500000):
            raise SystemExit(f'Expected a PNG data URL under 1.5 MB for {name}')
        try:
            from PIL import Image
        except ImportError:
            raise SystemExit('Install Python Pillow to build embedded PNG artwork')
        try:
            data = base64.b64decode(uri[len(prefix):],validate=True)
            with Image.open(io.BytesIO(data),formats=['PNG']) as source:
                if max(source.size)>1024:
                    raise ValueError('maximum dimension is 1024')
                if not include:
                    source.verify()
                    return None
                image = source.convert('RGBA')
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise SystemExit(f'Invalid PNG for {name}: {exc}')
        originals[name] = data
        # Version the conversion independently of profile edits. Hash the original
        # so versions also match across Pillow releases and native USB builds.
        ident = hashlib.sha256(b'palette4-128-v1\0'+data).hexdigest()[:24]
        if ident in pictures:
            return ident
        if max(image.size)>128:
            w,h = image.size
            image = image.resize((max(1,w*128//max(w,h)),max(1,h*128//max(w,h))),Image.Resampling.LANCZOS)
        # Index zero is transparent. Pack two 4-bit pixels into each byte.
        indexed = image.convert('RGB').quantize(colors=15)
        palette = indexed.getpalette()[:45]
        palette += [0]*(45-len(palette))
        colors = [int.from_bytes(bytes(palette[i:i+3]),'big') for i in range(0,45,3)]
        pixels = [v+1 if a>=128 else 0 for v,a in zip(indexed.tobytes(),image.getchannel('A').tobytes())]
        pixels.append(0)
        packed = bytes((a<<4)|b for a,b in zip(pixels[::2],pixels[1::2]))
        spec = [image.width,image.height,colors,base64.b64encode(packed).decode('ascii')]
        pictures[ident] = json.dumps(dict(id=ident,image=spec),separators=(',',':'))+'\n'
        costs[ident] = len(packed)+128  # palette and record allowance
        return ident

    inline = options.get('artwork',{})
    if not isinstance(inline,dict):
        raise SystemExit('artwork must map names to PNG data URLs')
    for key in bundled.keys() & inline.keys():
        uri = inline.pop(key)
        if uri == bundled[key]:
            continue
        if isinstance(uri,str) and uri.isascii() and hashlib.sha256(uri.encode()).hexdigest() == LEGACY_ART.get(key):
            continue
        raise SystemExit(f'Rename the custom upload "{key}" and its uses. This name is bundled.')
    originals = {}
    for key in inline:
        if key in elements or key in assets or not re.fullmatch('[a-z][a-z0-9_]{0,31}',key):
            raise SystemExit(f'Invalid or duplicate artwork name: {key}')
        assets[key] = 'Art_' + key
    elements.update(assets)
    backgrounds = options.get('backgrounds', list(bundled))
    if (not isinstance(backgrounds,list) or
            any(not isinstance(key,str) or key not in assets for key in backgrounds) or
            len(set(backgrounds)) != len(backgrounds)):
        raise SystemExit('backgrounds must list distinct artwork keys')

    def placement(entry):
        if not isinstance(entry, dict) or set(entry) - {'element','at','radius','size'}:
            raise ValueError(f'Invalid placement: {entry}')
        key, at, size = entry.get('element'), entry.get('at'), entry.get('size',1)
        if not isinstance(key,str) or not isinstance(at,str) or key not in elements or type(size) is not int or size not in (1,2,3):
            raise ValueError(f'Invalid element or size: {entry}')
        if at in slots and 'radius' not in entry:
            x, y = slots[at]
        else:
            match = re.fullmatch(r'(1[012]|[1-9])h([0-5][0-9])', str(at))
            radius = entry.get('radius', .5)
            if not match or type(radius) not in (int,float) or not 0 <= radius <= 1:
                raise ValueError(f'Invalid position: {entry}')
            hour, minute = map(int, match.groups())
            angle = (hour % 12 + minute/60)*math.pi/6
            x,y = round(radius*math.sin(angle),5), round(-radius*math.cos(angle),5)
        # Match JSON.stringify at the axes (0 vs -0.0) and at full radius.
        return [key,int(x) if x in (-1,0,1) else x,int(y) if y in (-1,0,1) else y,size]

    library, style_names, default_style = compile_styles(options,assets)
    pins = []
    styles = []
    names = set()
    fields = []
    for p in profiles:
        if (not isinstance(p, dict) or not {'name','layout'} <= set(p) <= {
                'name','shortName','layout','wind','minutes','slots','elements','background','adaptiveHands','style',*dial_schema}
            or not isinstance(p.get('adaptiveHands', False), bool)
            or not isinstance(p.get('minutes', True), bool)
            or not isinstance(p['name'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 +-]{0,23}', p['name'])
            or p['name'] in names or p['layout'] not in ('classic','plus','outdoor','hybrid','christmas','pom')
            or p.get('wind', 'm/s') not in ('km/h','kt','mph','m/s')):
            raise SystemExit(f'Invalid or duplicate profile: {p}')
        if 'style' in p and p['style'] not in style_names:
            raise SystemExit(f"{p['name']}: unknown watch style")
        if 'shortName' in p and (not isinstance(p['shortName'],str) or
                                 not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 +-]{0,9}',p['shortName'])):
            raise SystemExit(f"{p['name']}: expected a shortName of 1–10 characters")
        pins.append(style_names.index(p['style']) if 'style' in p else -1)
        names.add(p['name'])
        mapping = p.get('slots', {})
        bg = p.get('background', {})
        if not isinstance(bg,dict) or set(bg)-{'color','image'} or (
                'color' in bg and not re.fullmatch('#[0-9a-fA-F]{6}',str(bg['color']))) or (
                'image' in bg and (not isinstance(bg['image'],str) or bg['image'] not in assets)):
            raise SystemExit(f'Invalid background: {bg}')
        styles.append([int(bg['color'][1:],16) if 'color' in bg else None,
                       bg.get('image'),p.get('adaptiveHands',False)])
        if not isinstance(mapping, dict):
            raise SystemExit(f"{p['name']}: slots must be an object")
        for slot, element in mapping.items():
            if slot not in slots or not isinstance(element, str) or element not in elements:
                raise SystemExit(f"{p['name']}: invalid slot or element {slot} = {element}")
        entries = p.get('elements', [])
        if not isinstance(entries,list):
            raise SystemExit('elements must be an array')
        try:
            fields.append([[element, *slots[slot], -1 if element in assets else 1] for slot, element in mapping.items()]
                          + [placement(entry) for entry in entries])
        except ValueError as exc:
            raise SystemExit(str(exc))
        if len(fields[-1]) > 20:
            raise SystemExit(f"{p['name']}: at most 20 elements per profile")
        p['wind'] = p.get('wind','m/s')
        p['fields'] = fields[-1]

    order = [p['name'] for p in profiles]
    menu_names = [p.get('shortName',p['name']) for p in profiles]
    if len(set(menu_names)) != len(order):
        raise SystemExit('Profile picker names must be distinct')
    favorites = options.get('favorites',order[:6])
    if (not isinstance(favorites,list) or not 1 <= len(favorites) <= 6 or
            any(not isinstance(n,str) or n not in names for n in favorites) or len(set(favorites))!=len(favorites)):
        raise SystemExit('Choose 1 to 6 distinct favorites from the profile names')
    indices = [order.index(n) for n in favorites]
    settings = [[p['layout'],p['wind'],p.get('minutes',True),*dial_options(p,p['fields'])] for p in profiles]
    payload = {'version':3, 'revision':revision, 'order':order, 'favorites':indices, 'centerHold':hold,
               'styles':library,'defaultStyle':default_style,'stylePins':pins,
               'settings':settings,
               'profiles':{
        p['name']: [p['fields'], style] for p,style in zip(profiles,styles)
    }}
    used = {entry[0] for group in fields for entry in group} | {style[1] for style in styles}
    used.update(row[7] for row in library)
    if menu_names != order:
        payload['shortNames'] = [p.get('shortName') for p in profiles]
    if 'backgrounds' in options:
        payload['backgrounds'] = backgrounds
    used.update(backgrounds)
    # Keep the entire library in the editable source. Only referenced uploads
    # need a resource in the USB build and a thumbnail in the wireless update.
    downloads = {}
    for key,uri in inline.items():
        thumbnail = inline_image(key, uri, key in used)
        if thumbnail is None:
            del assets[key]
            elements.remove(key)
            continue
        downloads[key] = thumbnail
        ET.SubElement(images, 'bitmap', id=assets[key], filename='../build/artwork/'+key+'.png')
    if downloads:
        payload['artwork'] = downloads
    encoded = json.dumps(payload,separators=(',',':'))+'\n'
    if sum(costs.values())>49152 or len(encoded)>12000:
        encoded = None
    return SimpleNamespace(profiles=profiles,hold=hold,url=url,revision=revision,indices=indices,
                           bundled=bundled,backgrounds=backgrounds,short_names=payload.get('shortNames',[]),
                           library=library,default_style=default_style,pins=pins,
                           assets=assets,images=images,pictures=pictures,versions=downloads,art_bytes=sum(costs.values()),inline=originals.keys(),originals=originals,elements=elements,
                           settings=settings,styles=styles,fields=fields,encoded=encoded)


def write_download(catalog, folder):
    manifest = folder/'meridian-v3.json'
    art = folder/'watch-art'
    art.mkdir(exist_ok=True)
    for old in art.glob('*.json'):
        if re.fullmatch('[a-f0-9]{24}', old.stem) and (not catalog.encoded or old.stem not in catalog.pictures):
            old.unlink()
    if not catalog.encoded:
        manifest.unlink(missing_ok=True)
        return
    for ident, encoded in catalog.pictures.items():
        (art/(ident+'.json')).write_text(encoded)
    manifest.write_text(catalog.encoded)


def render_designer(template, config, local_art=(), bundled=None):
    """Keep local endpoints out of designer exports and escape inline script data."""
    public = dict(config) if isinstance(config,dict) else {'profiles':config}
    public.pop('updateUrl',None)
    for name,value in [('seed',public),('bundledArt',bundled or {}),('legacyArt',LEGACY_ART),
                       ('dialSchema',dial_schema),('fallbackStyles',fallback_styles),
                       ('localArt',local_art),('slots',slots),('metrics',metrics)]:
        data = json.dumps(value,ensure_ascii=False).replace('<',r'\u003c')
        template = re.sub(r'^const '+name+r' = .*;$',lambda _: 'const '+name+' = '+data+';',template,flags=re.M)
    return template
