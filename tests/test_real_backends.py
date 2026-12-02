"""Opt-in real CPU inference checks; ordinary CI never downloads model weights."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch


@unittest.skipUnless(os.environ.get('DOCFLOW_TEST_LOCAL_MODEL') == '1', 'Requires both cached model backends')
class RealBackends(unittest.TestCase):
    def test_real_onnx_and_forced_fallback_equivalence(self):
        import numpy as np
        import torch
        from docflow import embeddings
        torch.set_num_threads(2)
        doc = SimpleNamespace(headers=[{'text': t} for t in ['Резервное копирование', 'Access control', 'заголовок ' * 300]])
        with patch.object(embeddings, '_model', None):
            onnx = np.asarray([v for _, v in embeddings.embed_document(doc)])
        with patch.object(embeddings, '_model', None), patch.object(embeddings, 'load_onnx', side_effect=RuntimeError('Force fallback')):
            fallback = np.asarray([v for _, v in embeddings.embed_document(doc)])
        self.assertEqual(onnx.shape, (3, 384))
        self.assertTrue(np.allclose(np.linalg.norm(onnx, axis=1), 1, atol=1e-5))
        self.assertTrue(np.allclose(np.linalg.norm(fallback, axis=1), 1, atol=1e-5))
        self.assertTrue(np.all((onnx * fallback).sum(axis=1) >= .999))
        self.assertLess(float(np.abs(onnx - fallback).max()), .001)
