"""Q1(1): byte-level BPE, using the local MinBPE repository.

Training: split text, start with UTF-8 bytes, repeatedly merge the most
frequent adjacent pair inside chunks. Encoding applies learned merge ranks.
Source locations (relative to minbpe/minbpe/):
  base.py:13,25       get_stats(), merge(): count pairs and replace them.
  regex.py:19,36     GPT-4 split pattern, RegexTokenizer.train().
  regex.py:92,111    _encode_chunk(), encode_ordinary(): ranked merges.
  gpt4.py:29,60,81   recover_merges(), __init__(), _encode_chunk().
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "minbpe"))
from minbpe import GPT4Tokenizer, RegexTokenizer

CORPUS = "banana banana banana! 123123."

# Toy training with GPT-4's split pattern; 256 byte tokens + 6 merges.
toy = RegexTokenizer()
print("Corpus:", CORPUS)
print("Chunks:", toy.compiled_pattern.findall(CORPUS))
print("Initial bytes:", list(CORPUS.encode("utf-8")))
toy.train(CORPUS, vocab_size=256 + 6, verbose=True)
ids = toy.encode(CORPUS)
print("Toy token IDs:", ids)
print("Toy token pieces:", [toy.vocab[i] for i in ids])
print("Decoded:", toy.decode(ids))
assert toy.decode(ids) == CORPUS

# GPT4Tokenizer uses pretrained cl100k_base merges; it cannot be trained.
# First run may download the tokenizer data through tiktoken.
gpt4 = GPT4Tokenizer()
ids = gpt4.encode(CORPUS)
print("GPT-4 token IDs:", ids)
print("GPT-4 token pieces:", [gpt4.decode([i]) for i in ids])
assert gpt4.decode(ids) == CORPUS
