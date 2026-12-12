"""Save evidence from the internal AgentBeats rehearsal, without publishing."""
import argparse
import json
from pathlib import Path
from threading import Thread

from client import assess
from prepare import digest
from server import AgentServer, install_kit_path

ROOT = Path('/kit')


def launch(server):
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    args.directory.mkdir()
    install_kit_path(ROOT)
    with launch(AgentServer(('127.0.0.1', 0), ROOT, purple=True)) as purple:
        with launch(AgentServer(('127.0.0.1', 0), ROOT, candidate_url=purple.card_url)) as green:
            trials = (
                ('reference', 'historical', 'pass'),
                ('negative-control', 'historical', 'control-detected'),
                ('reference', 'community', 'pass'),
                ('reference-a2a', 'community', 'pass'),
                ('reference', 'temporal', 'pass'),
            )
            ok = True
            for mode, suite, expected in trials:
                participants = {'candidate': purple.card_url} if mode == 'reference-a2a' else {}
                result = assess(green.card_url, dict(participants=participants,
                                config=dict(mode=mode, suite=suite, evaluator='ARQUIA project rehearsal',
                                            relationship='project')))
                raw = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode()
                name = f'{mode}-{suite}.json'
                (args.directory / name).write_bytes(raw)
                print(f'{name} {result["outcome"]} sha256:{digest(raw)}', flush=True)
                ok &= result['outcome'] == expected
            green.shutdown()
        purple.shutdown()
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
