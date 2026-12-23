"""Download the Overture Maps extracts that tools/surface.py reads (about 300 MB, a minute or two).

usage: python3 tools/fetch_overture.py <output folder> [release, e.g. 2026-12-16.0]     needs: pip install pyarrow
"""
import os, sys, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
X0, Y0, X1, Y1 = -1.02, 51.36, 0.37, 51.74                     # the whole map, Reading to Shenfield
JOBS = {
    'bld': ('theme=buildings/type=building', 'id geometry height min_height num_floors roof_shape roof_height has_parts names class subtype', None),
    'part': ('theme=buildings/type=building_part', 'id building_id geometry height min_height num_floors roof_shape roof_height facade_color', None),
    'infra': ('theme=base/type=infrastructure', 'id geometry subtype class names height', 'bridge viaduct movable aqueduct pier boardwalk cantilever covered trestle'),
    'use': ('theme=base/type=land_use', 'id geometry subtype class names', 'park golf_course recreation_ground cemetery meadow nature_reserve grass pitch common village_green allotments zoo plant_nursery farmland'),
    'land': ('theme=base/type=land', 'id geometry subtype class names', 'tree wood forest scrub heath grassland grass'),
    'rail': ('theme=transportation/type=segment', 'id geometry subtype class names level_rules rail_flags connectors', None),
    'water': ('theme=base/type=water', 'id geometry subtype class names', None),
}
out, release = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '2026-12-16.0'
os.makedirs(out, exist_ok=True); proxy = os.environ.get('HTTPS_PROXY'); s3 = fs.S3FileSystem(anonymous=True, region='us-west-2', **({'proxy_options': proxy} if proxy else {}))
for name, (theme, cols, classes) in JOBS.items():
    box = lambda k: ds.field('bbox', k)
    keep = (box('xmin') < X1) & (box('xmax') > X0) & (box('ymin') < Y1) & (box('ymax') > Y0)
    if name == 'rail': keep &= ds.field('subtype') == 'rail'
    if classes: keep &= ds.field('class').isin(classes.split())
    t = ds.dataset(f'overturemaps-us-west-2/release/{release}/{theme}/', filesystem=s3, format='parquet').to_table(columns=cols.split(), filter=keep)
    pq.write_table(t, f'{out}/{name}.pq'); print(name, t.num_rows)
