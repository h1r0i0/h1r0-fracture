from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from Tools import References as refs


class GalleryTests(unittest.TestCase):
    def test_metadata_only(self):
        with self.assertRaises(ValueError):
            refs.fetch("https://media.valorant-api.com/assets/file.png")

    def test_filters_and_chromas(self):
        skin = dict(displayName="A", levels=[dict(streamedVideo="https://example.com/demo")],
                    chromas=[dict(uuid=str(i), displayName=str(i)) for i in range(2)])
        valorant = dict(data=[dict(category="Type::Melee", skins=[skin]), dict(category="Type::Gun")])
        cs = [dict(id=i, name=i, weapon=dict(name="item"),
                   category=dict(id="sfui_invpanel_filter_"+i)) for i in ("melee","gloves","other")]
        rows = list(refs.entries(cs, valorant))
        self.assertEqual(["melee","gloves","0","1"], [r["id"] for r in rows])
        self.assertEqual(["https://example.com/demo"], rows[-1]["clips"])

    def test_local_only(self):
        with TemporaryDirectory() as folder, patch.object(refs, "fetch") as fetch:
            root = Path(folder)
            url = "https://media.valorant-api.com/file.png"
            path = root / (refs.sha256(url.encode()).hexdigest()+".png")
            path.write_bytes(b"not an image")
            self.assertIsNone(refs.local_image(root, url)[0])
            refs.Image.new("RGB", (32, 32)).save(path)
            self.assertEqual((path.name, None), refs.local_image(root, url))
            fetch.assert_not_called()

    def test_no_remote_embedding(self):
        row = dict(name="<script>", kind="Knife", model="A", game="CS2", clips=[],
                   search="https://example.com", image="https://media.valorant-api.com/file.png", file=None)
        html = "".join(refs.gallery([row]))
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img", html)
        self.assertIn(row["image"], html)
