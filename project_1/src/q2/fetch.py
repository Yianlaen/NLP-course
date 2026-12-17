"""Download the pinned post-trained checkpoint and verify its two weight shards."""
from hashlib import file_digest
from huggingface_hub import snapshot_download
from data import LOCAL, MODEL, REV

SHARDS = [
    '26a93f066e1916adb13453dae5a0c707c0fbc71299ed98779571a907b8e74c61',
    'cb544bd9bfae93dc59b0f22b292f5933573854a7f9b97835c67060d7d910e188',
]

if __name__ == '__main__':
    files = ['config.json', 'tokenizer.json', 'tokenizer_config.json', 'chat_template.jinja',
             'model.safetensors.index.json', 'model.safetensors-00001-of-00002.safetensors',
             'model.safetensors-00002-of-00002.safetensors']
    if not all((LOCAL / item).is_file() for item in files):
        snapshot_download(MODEL, revision=REV, local_dir=LOCAL, allow_patterns=files)
    for name, sha in zip(files[-2:], SHARDS, strict=True):
        with (LOCAL / name).open('rb') as f:
            if file_digest(f, 'sha256').hexdigest() != sha:
                raise RuntimeError('Unexpected SHA256 for ' + name)
        print('Verified', name)
