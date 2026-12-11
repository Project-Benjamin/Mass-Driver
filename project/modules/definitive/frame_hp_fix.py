"""Make field Fix Frame HP use the same equipped tier as native battle.

Two bounded leaf functions in the four identical retail normal-menu overlays
are replaced in place. No data, descriptions, battle formulas or file sizes change.
"""
from __future__ import annotations

import hashlib
import struct

from modules.definitive import weight_fix
from shared.tools.xgfield import compress_lzss_retail, decompress_lzss

RESOURCES = (39, 2597, 2599, 2603)
SIZE = 153864
SOURCE_SHA256 = "82f84a24ac1fd1979754e1cc9c861405fb59ce95dd78db00a76f00c8f1bd177d"
OUTPUT_SHA256 = "127e49e011d822bbdb59b831427e7d6aca501a052ecba1813407002a485f2aaa"
WEIGHT_OUTPUT_SHA256 = "2b9d07dacddfe882a93a5fe8f4940f0f014175f8ecf949111b709c59c3415399"
HEAL_OFFSET, HEAL_SIZE = 0x1E5BC, 0x118
COST_OFFSET, COST_SIZE = 0x1F998, 0x90
HEAL_SOURCE_SHA256 = "8e7fc57bc8cfa095bf1dfd36ea6b9d288061d1c64498cb9f60a71521f765e1e0"
COST_SOURCE_SHA256 = "4fa6ebcd856b99819bbc71db4b244a5ef1b8bb5832386e6f1bc118280d5e8345"


class FrameHpFixError(ValueError):
    pass


def _i(opcode, left, right, immediate):
    return opcode << 26 | left << 21 | right << 16 | immediate & 0xFFFF


def _r(left, right, target, shift, function):
    return left << 21 | right << 16 | target << 11 | shift << 6 | function


class _Code:
    def __init__(self):
        self.words, self.labels, self.branches = [], {}, []

    def emit(self, *words):
        self.words.extend(words)

    def label(self, name):
        self.labels[name] = len(self.words)

    def branch(self, opcode, left, right, label):
        self.branches.append((len(self.words), opcode, left, right, label))
        self.emit(0)

    def finish(self, size):
        for index, op, left, right, label in self.branches:
            self.words[index] = _i(op, left, right, self.labels[label] - index - 1)
        if len(self.words) * 4 > size:
            raise FrameHpFixError("Frame HP leaf exceeds the exact retail function")
        self.words.extend([0] * (size // 4 - len(self.words)))
        return struct.pack(f"<{len(self.words)}I", *self.words)


def _heal_code():
    # Native leaf ABI: a0=menu data, a1=caster, a2=target, a3=action row;
    # stack+10 low byte: zero=character Ether, nonzero=Gear self repair.
    z,v0,v1,a0,a1,a2,a3,t0,t1,t2,sp,ra = 0,2,3,4,5,6,7,8,9,10,29,31
    c = _Code()
    c.emit(_r(a0,z,t2,0,33), _i(12,a1,a1,255),
           _r(z,a1,t0,2,0), _r(z,a1,v0,5,0), _r(v0,t0,v1,0,33),
           _r(z,a1,v0,7,0), _r(v1,v0,v1,0,33),
           _i(15,z,a0,0x8007), _i(9,a0,a0,0xD8A0),
           _i(36,sp,v0,0x10), _r(a0,v1,t1,0,33))
    c.branch(5,v0,z,'gear')
    c.emit(_i(12,a2,a2,255))  # Independent branch delay, both paths safe.
    # Character branch retains native table join, 16-bit HP store/reload and cap.
    c.emit(_r(z,a2,v0,2,0), _r(z,a2,v1,5,0), _r(v1,v0,v1,0,33),
           _r(z,a2,v0,7,0), _r(v0,v1,v0,0,33), _r(a0,v0,a1,0,33),
           _r(t0,t2,t0,0,33), _i(35,t0,a0,0x20), _i(12,a3,a3,255),
           _r(z,a3,v0,2,0), _r(v0,a3,v0,0,33), _r(z,v0,v0,3,0),
           _r(a0,v0,a0,0,33), _i(36,t1,v1,0x5B), _i(36,a0,v0,0x11), 0,
           _r(v0,v1,z,0,25), _i(37,a1,v0,0x4C), _r(z,z,v1,0,18),
           _r(v0,v1,v0,0,33), _i(41,a1,v0,0x4C),
           _i(37,a1,v1,0x4C), _i(37,a1,v0,0x4E), 0, _r(v0,v1,v0,0,43))
    c.branch(4,v0,z,'return')
    c.emit(0, _i(37,a1,v0,0x4E),
           2 << 26 | (0x801E36CC >> 2 & 0x3FFFFFF), _i(41,a1,v0,0x4C))
    c.label('gear')
    c.emit(_i(36,t1,v0,0xA0), _i(15,z,a0,0x8007),
           _r(z,v0,v1,2,0), _r(v1,v0,t0,0,33), _r(z,t0,t0,3,0),
           _r(t0,v0,t0,0,33), _r(z,t0,t0,2,0),
           _i(9,a0,a0,0xDFAC), _r(a0,t0,a0,0,33),
           _i(36,a0,a2,0x4F), _i(35,a0,a1,0x64), 0,
           _r(a1,a2,z,0,25), _i(13,z,a2,10), _r(z,z,v0,0,18),
           _i(35,a0,v1,0x60), 0,  # Two independent instructions after mflo.
           _r(v0,a2,z,0,27), 0, _r(z,z,v0,0,18),
           _r(v0,v1,v0,0,33), _r(a1,v0,v1,0,43))
    c.branch(4,v1,z,'return')
    c.emit(_i(43,a0,v0,0x60), _i(43,a0,a1,0x60))
    c.label('return')
    if len(c.words) != 68:
        raise FrameHpFixError("Shared native return address moved")
    c.emit(_r(ra,z,z,0,8), 0)
    return c.finish(HEAL_SIZE)


def _cost_code():
    # Preserve native battle rounding: floor(MaxHP/10)*tier*2/9,
    # truncate to u16, then round down to the nearest10 fuel.
    z,v0,v1,a0,a1,a2,a3,t0,ra = 0,2,3,4,5,6,7,8,31
    c = _Code()
    c.emit(_i(12,a1,a1,255), _r(z,a1,t0,2,0),
           _r(z,a1,v0,5,0), _r(v0,t0,v0,0,33),
           _r(z,a1,v1,7,0), _r(v0,v1,v0,0,33),
           _i(15,z,v1,0x8007), _i(9,v1,v1,0xDFAC), _r(v1,v0,v1,0,33),
           _i(35,v1,v0,0x64), _i(13,z,a2,10), _r(v0,a2,z,0,27),
           _i(36,v1,a3,0x4F), _r(t0,a0,t0,0,33), _r(z,z,v0,0,18),
           _i(35,t0,a0,0x4C), _r(z,a3,a3,1,0), _r(v0,a3,z,0,25),
           _i(13,z,a1,9), _r(z,z,v0,0,18),
           _i(9,a0,a0,0x5C8), 0, _r(v0,a1,z,0,27), 0,
           _r(z,z,v0,0,18), _i(12,v0,v0,0xFFFF), 0,
           _r(v0,a2,z,0,27), 0, _r(z,z,v0,0,18),
           _r(z,v0,v1,2,0), _r(v0,v1,v0,0,33), _r(z,v0,v0,1,0),
           _r(ra,z,z,0,8), _i(41,a0,v0,0x24))
    return c.finish(COST_SIZE)


HEAL_CODE, COST_CODE = _heal_code(), _cost_code()


def patch_frame_hp_menu(source: bytes) -> bytes:
    sha = lambda b: hashlib.sha256(b).hexdigest()
    if len(source) != SIZE or sha(source) != SOURCE_SHA256:
        raise FrameHpFixError("Clean USA retail normal-menu overlay required")
    if (sha(source[HEAL_OFFSET:HEAL_OFFSET+HEAL_SIZE]) != HEAL_SOURCE_SHA256
            or sha(source[COST_OFFSET:COST_OFFSET+COST_SIZE]) != COST_SOURCE_SHA256):
        raise FrameHpFixError("Native field Frame HP function preimage changed")
    output = bytearray(source)
    output[HEAL_OFFSET:HEAL_OFFSET+HEAL_SIZE] = HEAL_CODE
    output[COST_OFFSET:COST_OFFSET+COST_SIZE] = COST_CODE
    if sha(output) != OUTPUT_SHA256:
        raise FrameHpFixError("Field Frame HP output identity mismatch")
    return bytes(output)


def build_frame_hp_replacements(read_canonical, replacements=None):
    output = dict(replacements or {})
    copies = []
    for cid in RESOURCES:
        original = read_canonical(cid)
        current = output.get(cid, original)
        if cid == 39:
            if hashlib.sha256(original).hexdigest() != weight_fix.PACKED_MENU_SHA256:
                raise FrameHpFixError("Clean USA retail packed menu39 required")
            decoded = decompress_lzss(original,SIZE).data
        else:
            decoded = original
        repaired = patch_frame_hp_menu(decoded)
        composed = current != original
        if composed:
            # Only the exact existing canonical weight output is accepted;
            # the weight helper itself still accepts clean retail only.
            weighted = weight_fix.patch_menu(decoded)
            expected = compress_lzss_retail(weighted) if cid == 39 else weighted
            if current != expected:
                raise FrameHpFixError("Frame HP accepts only retail or the exact canonical weight repair")
            repaired = (repaired[:weight_fix.GAIN_START] + weight_fix.GAIN_AFTER
                        + repaired[weight_fix.GAIN_END:])
            if hashlib.sha256(repaired).hexdigest() != WEIGHT_OUTPUT_SHA256:
                raise FrameHpFixError("Composed weight/Frame HP output identity mismatch")
        output[cid] = compress_lzss_retail(repaired) if cid == 39 else repaired
        if cid == 39:
            declared=int.from_bytes(output[cid][:4],'little')
            if (not 0 <= declared-SIZE <= 7
                    or decompress_lzss(output[cid],declared).data != repaired+bytes(declared-SIZE)):
                raise FrameHpFixError("Frame HP menu failed native LZSS round trip")
        copies.append(dict(canonical=cid,source_sha256=hashlib.sha256(original).hexdigest(),input_sha256=hashlib.sha256(current).hexdigest(),output_sha256=hashlib.sha256(output[cid]).hexdigest(),decoded_output_sha256=hashlib.sha256(repaired).hexdigest(),weight_composed=composed))
    return output, dict(id='field_frame_hp_tier',behavior='Field Fix Frame HP uses the equipped native tier for healing and fuel, with the native HP cap and battle fuel rounding.',copies=copies,functions=[dict(offset=HEAL_OFFSET,bytes=HEAL_SIZE),dict(offset=COST_OFFSET,bytes=COST_SIZE)],unchanged=['on-foot Ether results','equipped parts and tier consumer','battle code and balance','descriptions','file size and save format'],runtime_status='untested')
