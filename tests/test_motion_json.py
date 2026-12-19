"""Tests for the motion JSON the importer writes for the GMod addon (flex tracks, morph names, music paths).

Run from the repository root:
    python -m unittest discover -s tests
"""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import import_vmd  # noqa: E402


def vmd_bytes(morphs=()) -> bytes:
    """A VMD with no bones, these (name, frame, weight) morph keys and no camera or properties."""
    out = bytearray(b"Vocaloid Motion Data 0002".ljust(30, b"\x00"))
    out += b"model".ljust(20, b"\x00")
    out += struct.pack("<I", 0)
    out += struct.pack("<I", len(morphs))
    for name, frame, weight in morphs:
        raw = name if isinstance(name, bytes) else name.encode("cp932")
        out += raw[:15].ljust(15, b"\x00") + struct.pack("<If", frame, weight)
    out += struct.pack("<III", 0, 0, 0)
    return bytes(out)


class MorphNameTests(unittest.TestCase):
    def test_names_decode_as_mmd_reads_them(self) -> None:
        cases = {
            "まばたき".encode("cp932"): "まばたき",
            "あ".encode("cp932") * 7 + b"\x82": "あ" * 7 + "\u30fb",  # cut at the 15th byte
            b"\x82\x00abc": "\u30fb",  # a lead byte before the NUL
            b"\x85\x40ok": "\u30fbok",  # a pair CP932 does not define takes both bytes
            b"a plain name longer than fifteen bytes": "a plain name lo",
            "ｷﾘｯ".encode("cp932"): "ｷﾘｯ",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(import_vmd.decode_vmd_morph_name(raw), expected)


class FlexTrackTests(unittest.TestCase):
    def write(self, folder: Path, name: str, morphs) -> Path:
        path = folder / name
        path.write_bytes(vmd_bytes(morphs))
        return path

    def test_every_named_morph_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            body = self.write(Path(tmp), "body.vmd", [("笑い", 0, 0.0), ("笑い", 10, 1.0), ("custom_morph", 0, 0.5)])
            tracks = {track["m"]: track for track in import_vmd.build_motion_json_flex_tracks(body)}
        self.assertEqual(sorted(tracks), ["custom_morph", "笑い"])
        self.assertEqual(tracks["笑い"]["g"], import_vmd.MOTION_FLEX_NAMES["笑い"])
        self.assertEqual(tracks["custom_morph"]["g"], "custom_morph")

    def test_face_vmds_merge_by_mmd_name(self) -> None:
        # なごみ and はぅ once shared a GMod name; they stay two tracks. The same MMD name in two files
        # is one track: the face VMD's keys replace the body VMD's zero placeholder.
        with tempfile.TemporaryDirectory() as tmp:
            body = self.write(Path(tmp), "body.vmd", [("なごみ", 0, 0.5), ("あ", 0, 0.0)])
            face = self.write(Path(tmp), "face.vmd", [("はぅ", 0, 0.25), ("あ", 0, 0.0), ("あ", 5, 1.0)])
            flexes, warnings = import_vmd.merge_motion_json_flex_tracks(body, [face])
        names = [track["m"] for track in flexes]
        self.assertEqual(sorted(names), ["あ", "なごみ", "はぅ"])
        self.assertEqual(len(names), len(set(names)))
        merged = next(track for track in flexes if track["m"] == "あ")
        self.assertEqual(merged["k"][-1], [5, 1.0])
        self.assertTrue(any("Replaced zero placeholder flex あ" in line for line in warnings))


class MusicPathTests(unittest.TestCase):
    def test_motion_manager_finds_music_of_both_importers(self) -> None:
        gmod = Path("G:/GarrysMod")
        music, root = import_vmd.gmod_music_file(gmod, "mmd_vmd_npc/music/dance_0123456789.mp3")
        self.assertEqual((music, root), (gmod / "garrysmod/sound/mmd_vmd_npc/music/dance_0123456789.mp3", gmod / "garrysmod/sound"))
        music, root = import_vmd.gmod_music_file(gmod, "data/mmd_vmd_npc/music/dance_0123456789.ogg")
        self.assertEqual((music, root), (gmod / "garrysmod/data/mmd_vmd_npc/music/dance_0123456789.ogg", gmod / "garrysmod/data/mmd_vmd_npc/music"))
        music, root = import_vmd.gmod_music_file(gmod, "data/../../cfg/config.cfg")
        self.assertNotIn(root, music.parents)


if __name__ == "__main__":
    unittest.main()
