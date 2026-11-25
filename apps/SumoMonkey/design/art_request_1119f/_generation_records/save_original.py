"""Copy a built-in imagegen original without altering its bytes; keep provenance."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
from datetime import datetime, timezone

from PIL import Image

job = json.loads(sys.argv[1])
source = Path(job.pop('source'))
destination = Path(job['output'])
record_path = Path(__file__).parent / (job['id'] + '.json')
if destination.exists():
    raise SystemExit(f'Refusing to overwrite existing output: {destination}')
for field, hash_field in [('prompt_path', 'prompt_sha256'), ('reference', 'reference_sha256')]:
    digest = hashlib.sha256(Path(job[field]).read_bytes()).hexdigest()
    if hash_field in job and digest != job[hash_field]:
        raise SystemExit(f'Input changed during generation: {job[field]}')
    job[hash_field] = digest
shutil.copy2(source, destination)
digest = hashlib.sha256(destination.read_bytes()).hexdigest()
assert digest == hashlib.sha256(source.read_bytes()).hexdigest()
with Image.open(destination) as image:
    size = list(image.size)
    image.verify()
job.update(tool='image_gen.imagegen', source=str(source), sha256=digest,
           bytes=destination.stat().st_size, native_size=size,
           saved_at=datetime.now(timezone.utc).isoformat(), postprocessing='none')
record_path.write_text(json.dumps(job, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'saved': job['id'], 'size': size, 'bytes': job['bytes']}))
