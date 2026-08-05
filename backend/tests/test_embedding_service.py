import unittest

from services.embedding_service import CHUNK_OVERLAP, CHUNK_SIZE, chunk_text


class ChunkTextTests(unittest.TestCase):
    def test_uses_configured_chunk_size_and_overlap(self):
        text = " ".join(f"word{index:03d}" for index in range(150))
        chunks = chunk_text(text)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= CHUNK_SIZE for chunk in chunks))
        shared_tail = chunks[0][-CHUNK_OVERLAP:].split()
        self.assertTrue(any(word in chunks[1] for word in shared_tail))

    def test_empty_text_has_no_chunks(self):
        self.assertEqual(chunk_text("  \n "), [])


if __name__ == "__main__":
    unittest.main()
