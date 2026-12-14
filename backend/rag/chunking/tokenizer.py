
from functools import lru_cache

from transformers import AutoTokenizer

from rag.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_tokenizer():

    return AutoTokenizer.from_pretrained(
        EMBEDDING_MODEL,
        local_files_only=True,
    )


def encode_text(text):

    tokenizer = get_tokenizer()

    return tokenizer.encode(
        text,
        add_special_tokens=False,
        truncation=False,
        verbose=False,
    )


def decode_tokens(tokens):

    tokenizer = get_tokenizer()

    return tokenizer.decode(
        tokens,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )


def count_tokens(text):

    return len(encode_text(text))
