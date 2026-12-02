"""Download only the exact pinned CPU model files, never execute remote code."""
import argparse
from huggingface_hub import hf_hub_download
from docflow.embeddings import MODEL, REVISION


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fallback', action='store_true')
    args = parser.parse_args()
    files = ['tokenizer.json', 'onnx/model.onnx']
    if args.fallback:
        files += ['model.safetensors', 'config.json', 'modules.json', 'sentence_bert_config.json',
                  'tokenizer_config.json', 'special_tokens_map.json', 'sentencepiece.bpe.model', '1_Pooling/config.json']
    for file in files:
        hf_hub_download(MODEL, file, revision=REVISION)
        print('Cached:', file, flush=True)


if __name__ == '__main__':
    main()
