import base64
import builtins
import importlib.util
import io
import json
import math
import struct
import threading
import unittest
from unittest.mock import Mock, call, patch

from novel_creator.cli import ToolError


extras_available = all(
    importlib.util.find_spec(name) is not None
    for name in ("lameenc", "markdown_it", "websockets")
)


class RealtimeConnection:
    def __init__(self, *, status="completed", send_audio=True, transcripts=None, frequencies=None):
        self.status = status
        self.send_audio = send_audio
        self.events = []
        self.requests = []
        self.transcripts = iter(transcripts) if transcripts is not None else None
        self.frequencies = iter(frequencies) if frequencies is not None else None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def send(self, message):
        request = json.loads(message)
        self.requests.append(request)
        if request["type"] == "session.update":
            self.events.append({"type": "session.updated", "session": request["session"]})
        else:
            response_id = f"resp_{len(self.requests)}"
            self.events.append({"type": "response.created", "response": {"id": response_id}})
            if self.send_audio:
                frequency = next(self.frequencies) if self.frequencies is not None else 20
                pcm = b"".join(
                    struct.pack("<h", round(10000 * math.sin(sample / frequency)))
                    for sample in range(4800)
                )
                self.events.append({
                    "type": "response.output_audio.delta",
                    "response_id": response_id,
                    "delta": base64.b64encode(pcm).decode("ascii"),
                })
            transcript = (next(self.transcripts) if self.transcripts is not None else
                          request["response"]["input"][0]["content"][0]["text"])
            if transcript is not None:
                self.events.append({
                    "type": "response.output_audio_transcript.done",
                    "response_id": response_id,
                    "transcript": transcript,
                })
            self.events.append({
                "type": "response.done",
                "response": {
                    "id": response_id,
                    "status": self.status,
                    "status_details": {"error": {"message": "private raw provider data"}},
                },
            })

    def recv(self, timeout):
        if self.events:
            return json.dumps(self.events.pop(0))
        raise TimeoutError("private raw provider data")


class AudiobookDependencyTests(unittest.TestCase):
    def test_missing_markdown_parser_explains_how_to_restore_base_dependencies(self):
        from novel_creator.audiobook_audio import prepare_text

        real_import = builtins.__import__

        def without_markdown(name, *args, **kwargs):
            if name == "markdown_it":
                raise ImportError("private path from import")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_markdown):
            with self.assertRaises(ToolError) as caught:
                prepare_text("Chapter prose.")
        self.assertIn("Markdown parser", str(caught.exception))
        self.assertIn("Reinstall novel-creator", str(caught.exception))
        self.assertNotIn("[audiobook]", str(caught.exception))
        self.assertNotIn("private path", str(caught.exception))

    def test_missing_audio_library_explains_how_to_install_extra(self):
        from novel_creator.audiobook_audio import require_audio_dependencies

        with patch.dict("sys.modules", {"lameenc": None}):
            with self.assertRaisesRegex(ToolError, r"novel-creator\[audiobook\]"):
                require_audio_dependencies()


@unittest.skipUnless(extras_available, "Install novel-creator[audiobook] for provider tests")
class AudiobookAudioTests(unittest.TestCase):
    def test_extracts_prose_and_nonstructural_ids(self):
        from novel_creator.audiobook_audio import prepare_text

        markdown = """---
chapter_id: chapter-123
title: Private filename
---
# `chapter-123` — Í birtu

## Við sjóinn (`scene-abc`)

<!-- private planning note -->
Þóra **sagði**: [Sjáðu þetta](https://secret.invalid/path "metadata").
Hún hvíslaði `scene-abc` aftur.

```json
{"chapter_id":"chapter-123","title":"Private JSON metadata"}
```

> „Jæja &amp; já.“
"""
        self.assertEqual(prepare_text(markdown), (
            "Í birtu\n\nVið sjóinn\n\nÞóra sagði: Sjáðu þetta. "
            "Hún hvíslaði scene-abc aftur.\n\n„Jæja & já.“"
        ))

    def test_strips_ids_beside_headings_and_preserves_literal_fences(self):
        from novel_creator.audiobook_audio import prepare_text

        markdown = (
            "# On the shore `chapter-harbour`\n"
            "## Arrival\n"
            "Scene ID: `scene-arrival`\n"
            "Mara walked onto the beach.\n\n"
            "```text\nA handwritten note.\n```\n"
        )
        self.assertEqual(
            prepare_text(markdown),
            "On the shore\n\nArrival\n\nMara walked onto the beach.\n\nA handwritten note.",
        )

    def test_draft_chapter_metadata_is_removed_with_dialogue_and_order_preserved(self):
        from novel_creator.audiobook_audio import prepare_text

        self.assertEqual(prepare_text(
            "# The Crossing\nChapter-ID: `chapter-river`\nStatus: draft\n\n"
            "## The shore\nScene-ID: scene-wait\n“Status: draft,” Mara read.\n\n"
            "## Across\nScene-ID: `scene-boat`\n\nThe boat arrived.\n\nScene-ID: evidence\n\nStatus: draft"
        ), "The Crossing\n\nThe shore\n\n“Status: draft,” Mara read.\n\n"
           "Across\n\nThe boat arrived.\n\nScene-ID: evidence\n\nStatus: draft")

    def test_revised_status_is_structural_only_after_chapter_metadata(self):
        from novel_creator.audiobook_audio import prepare_text

        self.assertEqual(prepare_text("# Return\nChapter-ID: chapter-return\nStatus: revised\n"
                                      "Mara listened.\nStatus: revised"), "Return\n\nMara listened. Status: revised")

    def test_keeps_headings_that_only_resemble_ids(self):
        from novel_creator.audiobook_audio import prepare_text

        self.assertEqual(
            prepare_text(
                "# Scene-setting\n"
                "## Chapter-by-chapter notes\n"
                "## Into the water {#water}\n"
                "### ID: first-wave | A wave\n"
                "#### A second wave | Scene ID: next-wave\n"
                "ID: `arrival`\n"
                "Mara walked onto the pier."
            ),
            "Scene-setting\n\nChapter-by-chapter notes\n\nInto the water\n\n"
            "A wave\n\nA second wave\n\nMara walked onto the pier.",
        )

    def test_preserves_dialogue_and_fenced_literal_notes(self):
        from novel_creator.audiobook_audio import prepare_text

        self.assertEqual(
            prepare_text(
                "---\nMara: I waited.\n---\nHere, she stayed.\n\n"
                "```yaml\nink: blue\n```\n\n"
                "```toml\nmessage = \"Wait for me.\"\n```\n"
            ),
            'Mara: I waited.\n\nHere, she stayed.\n\nink: blue\n\nmessage = "Wait for me."',
        )

    def test_stalled_send_has_a_private_timeout(self):
        from novel_creator.audiobook_audio import write_mp3

        class StalledConnection(RealtimeConnection):
            def __init__(self):
                super().__init__()
                self.interrupted = threading.Event()
                self.socket = self

            def shutdown(self, direction):
                self.interrupted.set()

            def send(self, message):
                if self.interrupted.wait(0.5):
                    raise OSError("private raw provider data")
                raise AssertionError("send should be interrupted after its deadline")

        connection = StalledConnection()
        with (
            patch("websockets.sync.client.connect", return_value=connection),
            patch("novel_creator.audiobook_audio._SEND_TIMEOUT", 0.01, create=True),
            self.assertRaisesRegex(ToolError, "timed out"),
        ):
            write_mp3("demo-key", "private chapter", io.BytesIO())

    def test_long_chapter_is_sent_in_order_and_encoded_as_mp3(self):
        from novel_creator.audiobook_audio import write_mp3

        chapter = ("Þóra beið. Enginn kom.\n\n" * 120) + ("Ó" * 1501)
        connection = RealtimeConnection()
        output = io.BytesIO()
        with patch("websockets.sync.client.connect", return_value=connection) as connect:
            write_mp3("demo-key", chapter, output)

        self.assertEqual(connect.call_args.args, (
            "wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini",
        ))
        self.assertEqual(connect.call_args.kwargs["additional_headers"], {
            "Authorization": "Bearer demo-key",
        })
        self.assertEqual(connection.requests[0]["session"]["audio"]["output"], {
            "format": {"type": "audio/pcm", "rate": 24000}, "voice": "marin",
        })
        responses = [request["response"] for request in connection.requests[1:]]
        self.assertGreater(len(responses), 1)
        self.assertTrue(all(response["conversation"] == "none" for response in responses))
        pieces = [response["input"][0]["content"][0]["text"] for response in responses]
        self.assertEqual("".join(pieces), chapter)
        mp3 = output.getvalue()
        self.assertGreater(len(mp3), 512)
        self.assertEqual(mp3[0], 0xFF)
        self.assertEqual(mp3[1] & 0xE0, 0xE0)

    def test_chapter_tail_is_appended_once_after_all_narration_before_flush(self):
        from novel_creator.audiobook_audio import write_mp3

        for chapter in ("Short chapter.", "Long chapter. " * 130):
            with self.subTest(chapter_length=len(chapter)):
                connection = RealtimeConnection()
                encoder = Mock()
                encoder.encode.return_value = b"encoded"
                encoder.flush.return_value = b"flushed"
                output = io.BytesIO()
                with (
                    patch("websockets.sync.client.connect", return_value=connection),
                    patch("lameenc.Encoder", return_value=encoder),
                ):
                    write_mp3("demo-key", chapter, output)

                narration_count = len(connection.requests) - 1
                narration_pcm = b"".join(
                    struct.pack("<h", round(10000 * math.sin(sample / 20)))
                    for sample in range(4800)
                )
                self.assertEqual(encoder.method_calls, [
                    call.set_in_sample_rate(24000),
                    call.set_channels(1),
                    call.set_bit_rate(64),
                    call.set_quality(2),
                    *[call.encode(narration_pcm)] * narration_count,
                    call.encode(bytes(36000)),  # 0.75 s at 24 kHz, 16-bit mono.
                    call.flush(),
                ])
                self.assertEqual(output.getvalue(), b"encoded" * (narration_count + 1) + b"flushed")

    def test_custom_delivery_is_applied_to_every_chunk_without_editing_manuscript(self):
        from novel_creator.audiobook_audio import write_mp3, _INSTRUCTIONS
        chapter = "“Wait,” Mara said. " * 130
        connection = RealtimeConnection()
        with patch("websockets.sync.client.connect", return_value=connection):
            write_mp3("demo-key", chapter, io.BytesIO(), voice="cedar", direction="Pause after dialogue.")
        self.assertEqual(connection.requests[0]["session"]["audio"]["output"]["voice"], "cedar")
        responses = [request["response"] for request in connection.requests[1:]]
        self.assertGreater(len(responses), 1)
        self.assertTrue(all(response["instructions"].startswith(_INSTRUCTIONS) and
                            "Pause after dialogue." in response["instructions"] for response in responses))
        self.assertEqual("".join(r["input"][0]["content"][0]["text"] for r in responses), chapter)

    def test_script_uses_one_chapter_tail_across_voice_switches(self):
        from novel_creator.audiobook_audio import SpeechPassage, write_script_mp3

        first = RealtimeConnection(frequencies=[12, 15, 18])
        second = RealtimeConnection(frequencies=[22])
        third = RealtimeConnection(frequencies=[28])
        connections = [first, second, third]
        passages = [
            SpeechPassage("The door slammed.", "marin", "Narrator delivery."),
            SpeechPassage("She listened. " * 100, "marin", "More quietly."),
            SpeechPassage("“Let me in,” he said.", "cedar", "Keep his words clipped."),
            SpeechPassage("She backed away.", "marin", None),
        ]
        encoder = Mock()
        encoder.encode.return_value = b"part"
        encoder.flush.return_value = b"end"
        output = io.BytesIO()
        with (
            patch("websockets.sync.client.connect", side_effect=connections) as connect,
            patch("lameenc.Encoder", return_value=encoder) as make_encoder,
        ):
            write_script_mp3("demo-key", passages, output)

        self.assertEqual(connect.call_count, 3)
        self.assertEqual([conn.requests[0]["session"]["audio"]["output"]["voice"] for conn in connections],
                         ["marin", "cedar", "marin"])
        responses = [request["response"] for conn in connections for request in conn.requests[1:]]
        pieces = [r["input"][0]["content"][0]["text"] for r in responses]
        self.assertEqual([pieces[0], "".join(pieces[1:3]), *pieces[3:]], [part.text for part in passages])
        directions = [r["instructions"] for r in responses]
        for index, note in enumerate(("Narrator delivery.", "More quietly.", "More quietly.",
                                     "Keep his words clipped.")):
            self.assertIn(note, directions[index])
            self.assertNotIn(note, pieces[index])
        self.assertNotIn("Apply these notes", directions[-1])
        make_encoder.assert_called_once()
        self.assertEqual(encoder.method_calls, [
            call.set_in_sample_rate(24000),
            call.set_channels(1),
            call.set_bit_rate(64),
            call.set_quality(2),
            *[call.encode(b"".join(
                struct.pack("<h", round(10000 * math.sin(sample / frequency)))
                for sample in range(4800)
            )) for frequency in (12, 15, 18, 22, 28)],
            call.encode(bytes(36000)),
            call.flush(),
        ])
        self.assertEqual(output.getvalue(), b"part" * 6 + b"end")

    def test_script_verifies_later_passage_before_encoding_it(self):
        from novel_creator.audiobook_audio import SpeechPassage, write_script_mp3

        first = RealtimeConnection()
        second = RealtimeConnection(transcripts=["Private unwanted intro."] * 2)
        encoder = Mock()
        encoder.encode.return_value = b"part"
        output = io.BytesIO()
        with (
            patch("websockets.sync.client.connect", side_effect=[first, second]),
            patch("lameenc.Encoder", return_value=encoder),
            self.assertRaisesRegex(ToolError, "Could not verify the narration opening") as caught,
        ):
            write_script_mp3("demo-key", [
                SpeechPassage("First words.", "marin", None),
                SpeechPassage("Next words.", "cedar", None),
            ], output)
        self.assertNotIn("Private unwanted intro", str(caught.exception))
        self.assertEqual(len(second.requests), 3)
        encoder.encode.assert_called_once()
        encoder.flush.assert_not_called()
        self.assertEqual(output.getvalue(), b"part")

    def test_unscripted_opening_is_discarded_and_retried(self):
        from novel_creator.audiobook_audio import write_mp3

        chapter = "Í birtu. Þóra beið."
        connection = RealtimeConnection(transcripts=["Of course, here is the chapter. " + chapter,
                                                     "Í BIRTU — Þóra beið!"], frequencies=[7, 20])
        output = io.BytesIO()
        with patch("websockets.sync.client.connect", return_value=connection):
            write_mp3("demo-key", chapter, output)
        self.assertEqual(len(connection.requests), 3)
        for request in connection.requests[1:]:
            self.assertEqual(request["response"]["input"][0]["content"][0]["text"], chapter)
        self.assertIn("No preamble", connection.requests[-1]["response"]["instructions"])
        clean = io.BytesIO()
        with patch("websockets.sync.client.connect", return_value=RealtimeConnection()):
            write_mp3("demo-key", chapter, clean)
        self.assertEqual(output.getvalue(), clean.getvalue())

    def test_missing_or_wrong_opening_fails_after_one_retry(self):
        from novel_creator.audiobook_audio import write_mp3

        for transcripts in ([None, None], ["A preface. Private words."] * 2,
                            ["Private", "Private"]):
            with self.subTest(transcripts=transcripts):
                connection = RealtimeConnection(transcripts=transcripts)
                output = io.BytesIO()
                with (patch("websockets.sync.client.connect", return_value=connection),
                      self.assertRaisesRegex(ToolError, "Could not verify the narration opening") as caught):
                    write_mp3("demo-key", "Private words.", output)
                self.assertEqual(caught.exception.code, 5)
                self.assertNotIn("Private", str(caught.exception))
                self.assertEqual(len(connection.requests), 3)
                self.assertEqual(output.getvalue(), b"")

    def test_rejects_empty_and_partial_provider_responses(self):
        from novel_creator.audiobook_audio import write_mp3

        for status, send_audio in (("completed", False), ("incomplete", True)):
            with self.subTest(status=status, send_audio=send_audio):
                connection = RealtimeConnection(status=status, send_audio=send_audio)
                with patch("websockets.sync.client.connect", return_value=connection):
                    with self.assertRaises(ToolError) as caught:
                        write_mp3("demo-key", "private chapter", io.BytesIO())
                for private in ("raw provider", "demo-key", "private chapter"):
                    self.assertNotIn(private, str(caught.exception))

    def test_scrubs_connection_failures(self):
        from novel_creator.audiobook_audio import write_mp3

        with patch("websockets.sync.client.connect", side_effect=OSError("demo-key raw error")):
            with self.assertRaises(ToolError) as caught:
                write_mp3("demo-key", "private chapter", io.BytesIO())
        self.assertNotIn("demo-key", str(caught.exception))
        self.assertNotIn("raw error", str(caught.exception))
