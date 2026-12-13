"""Pull the Korean translation out of a local Minecraft instance.

Run it after tools/sync.py (it reuses source/names.json and source/quests from that step):

    python tools/sync_ko.py --instance "B:/Modrinth/profiles/<pack>"

It writes:
    source/lang/ko_kr.json         quest text (FTB Quest Localizer's ko_kr.json)
    source/lang/ko_kr_inline.json  English -> Korean for text translated directly in the instance's quest files
    source/names_ko.json           Korean names for the items/entities/biomes/... in source/names.json

Names are looked up in ko_kr lang files, in game load order: vanilla < mods < kubejs < openloader
< resource packs enabled in options.txt. Anything without a Korean name is left out, and build.py
falls back to English for it.
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
import snbt  # noqa: E402
import sync  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, 'source')
HANGUL = re.compile('[\uac00-\ud7a3]')


def find_up(start, rel):
    """Look for rel in start and each parent folder (launcher folders sit above the instance)."""
    d = start
    while True:
        p = os.path.join(d, rel)
        if os.path.exists(p):
            return p
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def vanilla_ko(inst):
    """Vanilla ko_kr.json lives in the launcher's asset store, not in the client jar."""
    for idx in ('5.json', '1.20.json'):
        p = find_up(inst, os.path.join('meta', 'assets', 'indexes', idx)) \
            or find_up(inst, os.path.join('assets', 'indexes', idx))
        if not p:
            continue
        obj = json.load(open(p, encoding='utf-8'))['objects'].get('minecraft/lang/ko_kr.json')
        if not obj:
            continue
        h = obj['hash']
        f = os.path.join(os.path.dirname(os.path.dirname(p)), 'objects', h[:2], h)
        if os.path.isfile(f):
            return json.load(open(f, encoding='utf-8-sig'))
    print('warning: vanilla ko_kr.json not found; vanilla names stay English')
    return {}


def client_jar(inst, given):
    if given:
        return given
    vers = find_up(inst, os.path.join('meta', 'versions'))
    for j in sorted(glob.glob(os.path.join(vers, '1.20.1*', '*.jar')) if vers else [], reverse=True):
        try:
            if any(n.startswith('data/minecraft/advancements/') for n in zipfile.ZipFile(j).namelist()):
                return j
        except zipfile.BadZipFile:
            pass
    return None


def enabled_resource_packs(inst):
    """Zip/folder packs from options.txt, lowest priority first (the order the game applies them)."""
    opt = os.path.join(inst, 'options.txt')
    if not os.path.isfile(opt):
        return []
    for line in open(opt, encoding='utf-8', errors='replace'):
        if line.startswith('resourcePacks:'):
            try:
                packs = json.loads(line.split(':', 1)[1])
            except ValueError:
                return []
            return [os.path.join(inst, 'resourcepacks', p[5:]) for p in packs if p.startswith('file/')]
    return []


def inline_pairs(en_dir, ko_dir):
    """Walk the repo's (English) quest files next to the instance's and pair up strings that were
    translated in place. Only spots where both files have the same shape are compared."""
    pairs = {}

    def walk(a, b):
        if isinstance(a, dict) and isinstance(b, dict):
            for k in a.keys() & b.keys():
                walk(a[k], b[k])
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for x, y in zip(a, b):
                walk(x, y)
        elif isinstance(a, str) and isinstance(b, str) and a != b and HANGUL.search(b):
            pairs[a] = b

    for dp, _, fns in os.walk(en_dir):
        for fn in fns:
            if not fn.endswith('.snbt'):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), en_dir)
            other = os.path.join(ko_dir, rel)
            if os.path.isfile(other):
                walk(snbt.load(os.path.join(dp, fn)), snbt.load(other))
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--instance', required=True, help='path to the instance folder (the one with mods/ and kubejs/)')
    ap.add_argument('--client-jar', help='vanilla client jar (auto-detected for the Modrinth app)')
    args = ap.parse_args()
    inst = os.path.abspath(args.instance)

    # 1. quest text
    src = os.path.join(inst, 'kubejs', 'assets', 'ftbquestlocalizer', 'lang', 'ko_kr.json')
    if not os.path.isfile(src):
        sys.exit(f'No Korean quest lang file at {src}')
    shutil.copy(src, os.path.join(SOURCE, 'lang', 'ko_kr.json'))
    en = json.load(open(os.path.join(SOURCE, 'lang', 'en_us.json'), encoding='utf-8'))
    ko = json.load(open(src, encoding='utf-8-sig'))
    done = sum(1 for k in en if isinstance(ko.get(k), str) and HANGUL.search(ko[k]))
    print(f'quest text: {done}/{len(en)} keys in Korean, {len(set(en) - set(ko))} missing')

    # 2. text translated directly inside the instance's quest files
    pairs = inline_pairs(os.path.join(SOURCE, 'quests'), os.path.join(inst, 'config', 'ftbquests', 'quests'))
    with open(os.path.join(SOURCE, 'lang', 'ko_kr_inline.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(sorted(pairs.items())), f, indent=1, ensure_ascii=False)
    print(f'inline quest text: {len(pairs)} strings')

    # 3. Korean lang overlay, in game load order
    assets = sync.Assets()
    jar = client_jar(inst, args.client_jar)
    if jar:
        assets.add_zip(jar)
    else:
        print('warning: vanilla client jar not found; vanilla advancement titles stay English')
    mods = os.path.join(inst, 'mods')
    for fn in sorted(os.listdir(mods)):
        if fn.endswith('.jar'):
            assets.add_zip(os.path.join(mods, fn))
    if os.path.isdir(os.path.join(inst, 'kubejs', 'assets')):
        assets.add_dir(os.path.join(inst, 'kubejs'))
    ol = os.path.join(inst, 'config', 'openloader', 'resources')
    if os.path.isdir(ol):
        for pack in sorted(os.listdir(ol)):
            full = os.path.join(ol, pack)
            assets.add_dir(full) if os.path.isdir(full) else assets.add_zip(full)
    packs = enabled_resource_packs(inst)
    for p in packs:
        if os.path.isdir(p):
            assets.add_dir(p)
        elif os.path.isfile(p):
            assets.add_zip(p)
    print('resource packs:', ', '.join(os.path.basename(p) for p in packs) or 'none')

    lang = vanilla_ko(inst)
    for p in assets.files:
        if p.startswith('assets/') and p.endswith('/lang/ko_kr.json'):
            d = assets.json(p)
            if isinstance(d, dict):
                lang.update({k: v for k, v in d.items() if isinstance(v, str)})
    assets.lang = lang
    print(f'{len(lang)} Korean lang keys')

    # 4. names, keeping only the ones that have a Korean translation
    names = json.load(open(os.path.join(SOURCE, 'names.json'), encoding='utf-8'))
    rl = sync.rl

    def first(*keys):
        return next((lang[k] for k in keys if lang.get(k)), None)

    out = {'items': {}, 'entities': {}, 'biomes': {}, 'dimensions': {}, 'structures': {}, 'advancements': {}}
    for i in names.get('items', {}):
        ns, p = rl(i)
        d = p.replace('/', '.')
        v = first(f'item.{ns}.{d}', f'block.{ns}.{d}')
        if v:
            out['items'][i] = v
    for group, prefix in (('entities', 'entity'), ('biomes', 'biome'), ('dimensions', 'dimension'), ('structures', 'structure')):
        for x in names.get(group, {}):
            v = first('{}.{}.{}'.format(prefix, *rl(x.lstrip('#'))))
            if v:
                out[group][x] = v
    for a, info in names.get('advancements', {}).items():
        ns, p = rl(a)
        disp = (assets.json(f'data/{ns}/advancements/{p}.json') or {}).get('display') or {}
        title = sync.text_component(assets, disp.get('title'))
        desc = sync.text_component(assets, disp.get('description'))
        e = {}
        if title and HANGUL.search(title):
            e['title'] = title
        if desc and HANGUL.search(desc):
            e['description'] = desc
        if e:
            out['advancements'][a] = e
    with open(os.path.join(SOURCE, 'names_ko.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    for g, d in out.items():
        print(f'  {g}: {len(d)}/{len(names.get(g, {}))} in Korean')
    print('wrote source/names_ko.json')


if __name__ == '__main__':
    main()
