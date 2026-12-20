"""TPM unlock helper and installer against a scratch ESP, a fake event log and stubbed
systemd-pcrlock/cryptsetup/systemd-cryptenroll; never the real TPM, LUKS header or ESP."""
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
HELPER = REPO / 'tpm-unlock/arch-setups-tpm-unlock'
GUID = '4a67b082-0a4c-41cf-b6c7-440b29bb8c4f'


def load_helper():
    loader = importlib.machinery.SourceFileLoader('tpm_unlock', str(HELPER))
    spec = importlib.util.spec_from_loader('tpm_unlock', loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


tu = load_helper()


def h(label):
    return hashlib.sha256(label.encode()).hexdigest()


# Stub digests: what the fake pcrlock "measures" for a file or command line.
def stub_digest(kind, data):
    return hashlib.sha256(kind.encode() + b':' + data).hexdigest()


PCRLOCK_STUB = r'''#!/usr/bin/env python3
import hashlib, json, os, sys
args = sys.argv[1:]
if args[:2] == ['log', '--json=short']:
    sys.stdout.write(open(os.environ['TEST_LOG']).read()); sys.exit(0)
verb = args[0]
out = next(a.split('=', 1)[1] for a in args if a.startswith('--pcrlock='))
source = open(args[-1], 'rb').read()
kind, pcr = {'lock-pe': ('pe', 4), 'lock-kernel-initrd': ('initrd', 9), 'lock-kernel-cmdline': ('cmdline', 9)}[verb]
if kind == 'cmdline':
    source = source.rstrip(b'\n')
digest = hashlib.sha256(kind.encode() + b':' + source).hexdigest()
json.dump({'records': [{'pcr': pcr, 'digests': [{'hashAlg': 'sha256', 'digest': digest}]}]}, open(out, 'w'))
'''

# Stores LUKS tokens in $TEST_TOKENS; refuses TPM authorization unless a token
# sealed to this boot's PCRs ($TEST_LIVE_POLICY) exists, as the real TPM would.
CRYPTENROLL_STUB = r'''#!/usr/bin/env python3
import importlib.machinery, importlib.util, json, os, sys
state = os.environ['TEST_TOKENS']
tokens = json.load(open(state))
args = sys.argv[1:]
open(os.environ['TEST_CALLS'], 'a').write('cryptenroll ' + ' '.join(args[1:]) + '\n')
for arg in args:
    if arg.startswith('--wipe-slot='):
        slot = arg.split('=', 1)[1]
        tokens = {k: t for k, t in tokens.items() if t['keyslots'] != [slot]}
        json.dump(tokens, open(state, 'w')); sys.exit(0)
if '--unlock-tpm2-device=auto' in args and os.environ['TEST_LIVE_POLICY'] not in [t.get('tpm2-policy-hash') for t in tokens.values()]:
    print('TPM policy does not match current system state', file=sys.stderr); sys.exit(1)
if not any(a.startswith('--unlock-') for a in args) and not os.environ.get('TEST_PASSWORD_OK'):
    sys.exit(1)
spec = next(a.split('=', 1)[1] for a in args if a.startswith('--tpm2-pcrs='))
values = {int(item.split(':')[0]): item.split('=')[1] for item in spec.split('+')}
loader = importlib.machinery.SourceFileLoader('tu', os.environ['TEST_HELPER'])
module = importlib.util.module_from_spec(importlib.util.spec_from_loader('tu', loader)); loader.exec_module(module)
used = {int(t['keyslots'][0]) for t in tokens.values()} | {0, 1}
slot = min(set(range(2, 32)) - used)
tokens[str(max([int(k) for k in tokens] + [-1]) + 1)] = {'type': 'systemd-tpm2', 'keyslots': [str(slot)], 'tpm2-pcrs': [4, 7, 9, 12],
    'tpm2-pcr-bank': 'sha256', 'tpm2-policy-hash': module.policy_hash(values)}
json.dump(tokens, open(state, 'w'))
'''

CRYPTSETUP_STUB = r'''#!/usr/bin/env python3
import json, os, sys
assert sys.argv[1:3] == ['luksDump', '--dump-json-metadata']
print(json.dumps({'keyslots': {}, 'tokens': json.load(open(os.environ['TEST_TOKENS']))}))
'''


def stub(directory, name, body):
    path = directory / name
    path.write_text(body)
    path.chmod(0o755)


class PureFunctions(unittest.TestCase):
    def test_policy_hash_marshals_tpm2_policy_pcr(self):
        values = {pcr: '00' * 32 for pcr in (4, 7, 9, 12)}
        pcr_digest = hashlib.sha256(bytes(128)).digest()
        # TPML_PCR_SELECTION: count 1, TPM_ALG_SHA256, 3 select bytes for PCRs 4,7 | 9,12.
        selection = bytes.fromhex('00000001' '000b' '03' '901200')
        expected = hashlib.sha256(bytes(32) + bytes.fromhex('0000017f') + selection + pcr_digest).hexdigest()
        self.assertEqual(tu.policy_hash(values), expected)

    def test_extend_matches_tpm_semantics(self):
        self.assertEqual(tu.extend([h('a')]), hashlib.sha256(bytes(32) + bytes.fromhex(h('a'))).hexdigest())
        self.assertEqual(tu.extend([]), '00' * 32)

    def test_command_line_matches_systemd_boot(self):
        fields = {'linux': ['/omarchy-x/linux-omarchy-abc/vmlinuz'], 'initrd': ['/omarchy-x/linux-omarchy-abc/initramfs.img'],
                  'options': ['root=/dev/mapper/root rw', 'quiet']}
        self.assertEqual(tu.entry_command_line(fields),
                         'initrd=\\omarchy-x\\linux-omarchy-abc\\initramfs.img root=/dev/mapper/root rw quiet')

    def test_eligibility(self):
        fields = {'linux': ['/k'], 'initrd': ['/i'], 'options': ['rw']}
        self.assertIsNone(tu.eligible(Path('omarchy-a-linux-omarchy-abc.conf'), fields))
        self.assertIsNone(tu.eligible(Path('omarchy-a-linux-omarchy-abc-previous.conf'), fields))
        self.assertEqual(tu.eligible(Path('omarchy-a-linux-omarchy-abc-snapshot-784.conf'), fields), 'snapshot entry')
        self.assertIn('uki', tu.eligible(Path('x.conf'), dict(fields, uki=['/u.efi'])))
        self.assertIsNotNone(tu.eligible(Path('x.conf'), dict(fields, initrd=['/i', '/j'])))

    def test_boot_model_refuses_unmodelled_logs(self):
        log = make_log(['pe-loader', 'pe-kernel'], 'cmd', 'initrd')
        tu.boot_model(log)
        extra = json.loads(json.dumps(log))
        extra['log'].append({'pcr': 4, 'event': 'efi-boot-services-application', 'sha256': h('x'), 'description': 'File: \\x.efi'})
        with self.assertRaises(tu.Failure):
            tu.boot_model(extra)
        mismatch = json.loads(json.dumps(log))
        mismatch['pcrs'][0]['hashMatchesEventLog'] = False
        with self.assertRaises(tu.Failure):
            tu.boot_model(mismatch)

    def test_predict_replays_only_replaced_records(self):
        model = tu.boot_model(make_log(['pe-loader', 'pe-kernel'], 'cmd', 'initrd'))
        self.assertEqual(tu.predict(model, tu.booted_digests(model)), model['live'])
        changed = dict(tu.booted_digests(model), kernel=h('new kernel'))
        predicted = tu.predict(model, changed)
        self.assertNotEqual(predicted[4], model['live'][4])
        self.assertEqual({pcr: predicted[pcr] for pcr in (7, 9, 12)}, {pcr: model['live'][pcr] for pcr in (7, 9, 12)})

    def test_plan_keeps_live_and_wanted_and_wipes_the_rest(self):
        live = {pcr: h('live%d' % pcr) for pcr in (4, 7, 9, 12)}
        new = {pcr: h('new%d' % pcr) for pcr in (4, 7, 9, 12)}
        found = [{'entry': 'new.conf', 'values': new}, {'entry': 'prev.conf', 'values': live}]
        slots = {3: 'stale', 4: tu.policy_hash(live), 5: tu.policy_hash(live)}
        enroll, wipe = tu.plan(found, live, slots)
        self.assertEqual([t['entry'] for t in enroll], ['new.conf'])
        self.assertEqual(wipe, [3, 5])

    def test_unmanaged_tokens_are_left_alone(self):
        managed = {'type': 'systemd-tpm2', 'keyslots': ['3'], 'tpm2-pcrs': [4, 7, 9, 12], 'tpm2-pcr-bank': 'sha256'}
        self.assertTrue(tu.is_managed(managed))
        self.assertFalse(tu.is_managed(dict(managed, **{'tpm2-pin': True})))
        self.assertFalse(tu.is_managed(dict(managed, **{'tpm2-pcrs': [7]})))
        self.assertFalse(tu.is_managed(dict(managed, **{'tpm2-pubkey': 'AAAA'})))
        self.assertFalse(tu.is_managed({'type': 'systemd-recovery', 'keyslots': ['0']}))


def make_log(pe, cmdline_digest, initrd_digest, loader='\\EFI\\BOOT\\BOOTX64.EFI', kernel='\\k\\vmlinuz'):
    """A minimal event log whose PCRs 4/7/9/12 are exactly the replay of its records."""
    def digest(value):
        return value if len(value) == 64 else h(value)
    records = [
        {'pcr': 7, 'event': 'efi-variable-driver-config', 'sha256': h('SecureBoot'), 'description': 'Variable: SecureBoot'},
        {'pcr': 4, 'event': 'efi-action', 'sha256': h('action'), 'description': 'Action: Calling EFI Application from Boot Option'},
        {'pcr': 4, 'event': 'separator', 'sha256': h('sep'), 'description': 'Separator: Success (0x00)'},
        {'pcr': 7, 'event': 'separator', 'sha256': h('sep'), 'description': 'Separator: Success (0x00)'},
        {'pcr': 4, 'event': 'efi-boot-services-application', 'sha256': digest(pe[0]), 'description': 'File: ' + loader},
        {'pcr': 4, 'event': 'efi-boot-services-application', 'sha256': digest(pe[1]), 'description': 'File: ' + kernel},
        {'pcr': 12, 'event': 'ipl', 'sha256': digest(cmdline_digest), 'description': 'String: ...'},
        {'pcr': 9, 'event': 'event-tag', 'sha256': digest(cmdline_digest), 'description': 'Linux: kernel command line'},
        {'pcr': 9, 'event': 'event-tag', 'sha256': digest(initrd_digest), 'description': 'Linux: initrd'},
    ]
    pcrs = [{'pcr': pcr, 'hashMatchesEventLog': True,
             'observedSHA256': tu.extend([r['sha256'] for r in records if r['pcr'] == pcr])} for pcr in (4, 7, 9, 12)]
    return {'log': records, 'pcrs': pcrs}


class Fixture(unittest.TestCase):
    """A booted kernel A, an update to kernel B, then a reboot into B."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='tpm-unlock-')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.esp = self.base / 'esp'
        (self.esp / 'EFI/BOOT').mkdir(parents=True)
        (self.esp / 'loader/entries').mkdir(parents=True)
        (self.esp / 'EFI/BOOT/BOOTX64.EFI').write_bytes(b'MZ systemd-boot')
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        stub(self.bin, 'pcrlock', PCRLOCK_STUB)
        stub(self.bin, 'systemd-cryptenroll', CRYPTENROLL_STUB)
        stub(self.bin, 'cryptsetup', CRYPTSETUP_STUB)
        self.efivars = self.base / 'efivars'
        self.efivars.mkdir()
        self.tokens = self.base / 'tokens.json'
        self.tokens.write_text(json.dumps({
            '0': {'type': 'systemd-recovery', 'keyslots': ['0']},
            '2': {'type': 'systemd-tpm2', 'keyslots': ['3'], 'tpm2-pcrs': [4, 7, 9, 12], 'tpm2-pcr-bank': 'sha256',
                  'tpm2-policy-hash': 'stale'},
            '5': {'type': 'systemd-tpm2', 'keyslots': ['9'], 'tpm2-pcrs': [7], 'tpm2-pcr-bank': 'sha256',
                  'tpm2-policy-hash': 'someone-elses'}}))
        self.calls = self.base / 'calls'
        self.calls.write_text('')
        self.log = self.base / 'log.json'
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        ARCH_SETUPS_TPM_PCRLOCK=str(self.bin / 'pcrlock'), ARCH_SETUPS_ESP=str(self.esp),
                        ARCH_SETUPS_EFIVARS=str(self.efivars), ARCH_SETUPS_TPM_DEVICE='/dev/fake-luks',
                        ARCH_SETUPS_TPM_LOCK=str(self.base / 'lock'), TEST_LOG=str(self.log), TEST_TOKENS=str(self.tokens),
                        TEST_CALLS=str(self.calls), TEST_HELPER=str(HELPER))
        self.add_kernel('aaa', b'kernel A', b'initrd A')
        self.write_entry('omarchy-x-linux-omarchy-aaa.conf', 'aaa', 'rw quiet')
        self.boot('omarchy-x-linux-omarchy-aaa.conf', 'aaa', 'rw quiet')

    def add_kernel(self, key, kernel, initrd):
        directory = self.esp / ('omarchy-x/linux-omarchy-%s' % key)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'vmlinuz').write_bytes(kernel)
        (directory / 'initramfs.img').write_bytes(initrd)

    def write_entry(self, name, key, options):
        base = '/omarchy-x/linux-omarchy-%s/' % key
        (self.esp / 'loader/entries' / name).write_text(
            'title Omarchy\nlinux   %svmlinuz\ninitrd  %sinitramfs.img\noptions %s\n' % (base, base, options))

    def boot(self, entry, key, options):
        """Record the event log of booting this entry, and which TPM policy it satisfies."""
        directory = self.esp / ('omarchy-x/linux-omarchy-%s' % key)
        cmdline = 'initrd=\\omarchy-x\\linux-omarchy-%s\\initramfs.img %s' % (key, options)
        log = make_log([stub_digest('pe', b'MZ systemd-boot'), stub_digest('pe', (directory / 'vmlinuz').read_bytes())],
                       stub_digest('cmdline', cmdline.encode()), stub_digest('initrd', (directory / 'initramfs.img').read_bytes()))
        self.log.write_text(json.dumps(log))
        (self.efivars / ('LoaderEntrySelected-%s' % GUID)).write_bytes(b'\x06\x00\x00\x00' + (entry + '\0').encode('utf-16-le'))
        self.env['TEST_LIVE_POLICY'] = tu.policy_hash({r['pcr']: r['observedSHA256'] for r in log['pcrs']})

    def helper(self, *args, **env):
        return subprocess.run([str(HELPER), *args], env=dict(self.env, **env), capture_output=True, text=True)

    def tokens_by_slot(self):
        return {t['keyslots'][0]: t for t in json.loads(self.tokens.read_text()).values()}


class HelperFlow(Fixture):
    def test_password_boot_cannot_refresh_unattended(self):
        result = self.helper('refresh')
        self.assertEqual(result.returncode, 1)
        self.assertIn('sudo arch-setups-tpm-unlock enroll', result.stderr)
        self.assertEqual(self.helper('refresh', '--hook').returncode, 0)
        self.assertNotIn('--tpm2-device', self.calls.read_text())

    def test_enroll_then_update_then_reboot(self):
        status = self.helper('status', '--check')
        self.assertEqual(status.returncode, 1, status.stdout + status.stderr)
        self.assertIn('(verified)', status.stdout)

        key = self.base / 'password'
        key.write_text('secret')
        result = self.helper('enroll', '--key-file', str(key))
        self.assertEqual(result.returncode, 0, result.stderr)
        slots = self.tokens_by_slot()
        self.assertNotIn('3', slots, 'the stale managed slot is wiped')
        self.assertEqual(slots['9']['tpm2-policy-hash'], 'someone-elses', 'unmanaged TPM tokens stay')
        self.assertIn('0', slots, 'recovery stays')
        self.assertEqual(self.env['TEST_LIVE_POLICY'], slots['2']['tpm2-policy-hash'])
        self.assertEqual(self.helper('status', '--check').returncode, 0)

        # Kernel update: B becomes the default, A the previous entry.
        self.add_kernel('bbb', b'kernel B', b'initrd B')
        (self.esp / 'loader/entries/omarchy-x-linux-omarchy-aaa.conf').rename(
            self.esp / 'loader/entries/omarchy-x-linux-omarchy-aaa-previous.conf')
        self.write_entry('omarchy-x-linux-omarchy-bbb.conf', 'bbb', 'rw quiet')
        self.write_entry('omarchy-x-linux-omarchy-bbb-snapshot-7.conf', 'bbb', 'rw quiet rootflags=subvol=@/.snapshots/7')
        result = self.helper('refresh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--unlock-tpm2-device=auto', self.calls.read_text())
        self.assertEqual(len([t for t in self.tokens_by_slot().values() if tu.is_managed(t)]), 2)

        # Reboot into B: its slot unlocks, and the refresh is then a no-op.
        self.boot('omarchy-x-linux-omarchy-bbb.conf', 'bbb', 'rw quiet')
        status = self.helper('status', '--check')
        self.assertEqual(status.returncode, 0, status.stdout)
        self.assertIn('snapshot entry', status.stdout)
        before = self.calls.read_text()
        self.assertEqual(self.helper('refresh').returncode, 0)
        self.assertEqual(self.calls.read_text(), before)

        # A is removed later: its slot goes, B's stays.
        (self.esp / 'loader/entries/omarchy-x-linux-omarchy-aaa-previous.conf').unlink()
        self.assertEqual(self.helper('refresh').returncode, 0)
        managed = [t for t in self.tokens_by_slot().values() if tu.is_managed(t)]
        self.assertEqual([t['tpm2-policy-hash'] for t in managed], [self.env['TEST_LIVE_POLICY']])

        result = self.helper('disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(self.tokens_by_slot()), ['0', '9'])

    def test_wrong_command_line_model_is_refused(self):
        self.boot('omarchy-x-linux-omarchy-aaa.conf', 'aaa', 'rw quiet extra-from-loader')
        result = self.helper('enroll', '--key-file', '/dev/null')
        self.assertEqual(result.returncode, 1)
        self.assertIn('command line predicted', result.stderr)
        self.assertNotIn('--tpm2-device', self.calls.read_text())


class Installer(Fixture):
    def setUp(self):
        super().setUp()
        self.root = self.base / 'root'
        self.root.mkdir()
        self.enabled = self.base / 'enabled'
        for name, body in {
            'omarchy-boot-backend': 'echo systemd-boot',
            'systemd-analyze': '[[ $1 == has-tpm2 ]] && exit "${TEST_TPM:-0}"; exit 0',
            'findmnt': 'echo /dev/mapper/root',
            'lsblk': 'printf "btrfs\\ncrypto_LUKS\\n\\n"',
            'systemctl': ('[[ $1 == is-enabled ]] && { [[ -f "$TEST_ENABLED" ]] && echo enabled || echo disabled; exit 0; }\n'
                          '[[ $1 == enable ]] && touch "$TEST_ENABLED"\n[[ $1 == disable ]] && rm -f "$TEST_ENABLED"\nexit 0'),
            'sudo': 'exit 99', 'pkexec': 'exit 99',
        }.items():
            stub(self.bin, name, '#!/bin/bash\n' + body + '\n')
        self.env.update(ARCH_SETUPS_ROOT=str(self.root), ARCH_SETUPS_AUTOMATED='1', TEST_ENABLED=str(self.enabled),
                        HOME=str(self.base / 'home'), XDG_STATE_HOME=str(self.base / 'state'),
                        ARCH_SETUPS_GREETD_CONF=str(self.base / 'greetd.toml'))
        (self.base / 'greetd.toml').write_text('[general]\nservice = "omarchy-login"\n')

    def installer(self, *args, **env):
        return subprocess.run(['bash', str(REPO / 'install-tpm-unlock.sh'), *args], env=dict(self.env, **env),
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)

    def test_without_tpm_nothing_happens(self):
        result = self.installer(TEST_TPM='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('No usable TPM2', result.stdout)
        self.assertFalse((self.root / 'usr').exists())

    def test_autologin_is_refused(self):
        (self.base / 'greetd.toml').write_text('[initial_session]\nuser = "me"\n')
        result = self.installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn('automatic login', result.stderr)

    def test_install_enroll_rerun_and_disable(self):
        result = self.installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('not enrolled yet', result.stdout)
        for path in ('usr/local/bin/arch-setups-tpm-unlock', 'etc/systemd/system/arch-setups-tpm-unlock.service',
                     'etc/pacman.d/hooks/99-arch-setups-tpm-unlock.hook'):
            self.assertTrue((self.root / path).is_file(), path)
        self.assertTrue(self.enabled.exists())

        key = self.base / 'password'
        key.write_text('secret')
        self.assertEqual(self.helper('enroll', '--key-file', str(key)).returncode, 0)
        result = self.installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('already installed', result.stdout)

        result = self.installer('--disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / 'usr/local/bin/arch-setups-tpm-unlock').exists())
        self.assertFalse(self.enabled.exists())
        self.assertEqual(sorted(self.tokens_by_slot()), ['0', '9'])


if __name__ == '__main__':
    unittest.main()
