"""Read k10temp's control temperature. One poller, no privileged access.

The first successful probe binds to one hwmon directory. Open it again on
each sample, check its identity and driver, then read the current value.
Missing or malformed samples return zero so the caller can stop the load.
"""


def sensor(p):
    h, here, rel, ptr = p.hex, p.label, p.rel, p.ptr
    j, short = p.jump, p.short
    p.bss('hw_identity', 24, 8)   # index + 1, st_dev, st_ino
    p.align(16)
    here('temperature')
    # EBX = candidate index, EBP = open directory, R12D = read length.
    # A 256-byte stack buffer holds the path, file contents or Linux stat.
    h('53 55 41 54 48 81 ec 00 01 00 00')
    h('8b 1d'); rel('hw_identity')
    h('85 db'); short('74', 'hw_probe')
    h('ff cb')

    here('hw_probe')
    h('48 89 e7 be 00 01 00 00 ba'); ptr('hw_path')
    h('89 d9 31 c0'); p.lib('snprintf')
    h('3d 00 01 00 00'); j('0f 83', 'hw_bad')
    # open(path, O_RDONLY | O_DIRECTORY | O_CLOEXEC). The hwmon directory
    # itself is typically a symlink, unlike the attributes inside it.
    h('48 89 e7 be 00 00 09 00 31 d2 b8 02 00 00 00 0f 05')
    h('85 c0'); j('0f 88', 'hw_next')
    h('89 c5 be'); ptr('hw_name')
    p.call('hw_read')
    h('83 f8 08'); j('0f 85', 'hw_skip')
    h('48 ba'); p.raw(b'k10temp\n')
    h('48 39 14 24'); j('0f 85', 'hw_skip')

    # fstat on the same directory descriptor used for both attribute reads.
    # Reject index reuse on device removal, even for another k10temp device.
    h('89 ef 48 89 e6 b8 05 00 00 00 0f 05 85 c0')
    j('0f 85', 'hw_skip')
    h('48 8b 04 24 48 8b 54 24 08')
    h('8b 0d'); rel('hw_identity')
    h('85 c9'); short('74', 'hw_first')
    h('48 3b 05'); rel('hw_identity', 8)
    j('0f 85', 'hw_skip')
    h('48 3b 15'); rel('hw_identity', 16)
    j('0f 85', 'hw_skip')
    short('eb', 'hw_value')

    here('hw_first')
    h('48 89 05'); rel('hw_identity', 8)
    h('48 89 15'); rel('hw_identity', 16)
    h('8d 43 01 89 05'); rel('hw_identity')
    here('hw_value')
    h('be'); ptr('hw_input')
    p.call('hw_read')
    h('41 89 c4 89 ef b8 03 00 00 00 0f 05 85 c0'); short('75', 'hw_bad')

    # Require exactly 4..6 decimal digits, no leading zero, and one LF.
    # Accepted range is 1,000..125,000 millidegrees. The lower trip point
    # for the actual cooling test is enforced separately by the poller.
    h('41 8d 4c 24 ff 83 f9 04'); short('72', 'hw_bad')
    h('83 f9 06'); short('77', 'hw_bad')
    h('80 3c 0c 0a'); short('75', 'hw_bad')
    h('80 3c 24 30'); short('74', 'hw_bad')
    h('48 89 e6 31 c0')
    here('hw_digit')
    h('0f b6 16 83 ea 30 83 fa 09'); short('77', 'hw_bad')
    h('6b c0 0a 01 d0 48 ff c6'); short('e2', 'hw_digit')
    h('3d'); p.u32(125000); short('76', 'hw_return')
    here('hw_bad')
    h('31 c0')
    here('hw_return')
    h('48 81 c4 00 01 00 00 41 5c 5d 5b c3')

    here('hw_skip')
    h('89 ef b8 03 00 00 00 0f 05 85 c0'); short('75', 'hw_bad')
    here('hw_next')
    h('8b 05'); rel('hw_identity')
    h('85 c0'); short('75', 'hw_bad')
    h('ff c3 81 fb 00 01 00 00'); j('0f 82', 'hw_probe')
    short('eb', 'hw_bad')

    # openat(dirfd, attribute, O_RDONLY | O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC).
    # Read into the caller's stack buffer, confirm EOF and close on all paths.
    here('hw_read')
    h('89 ef ba 00 08 0a 00 b8 01 01 00 00 0f 05 85 c0')
    short('78', 'hw_failed')
    h('89 c7 48 8d 74 24 08 ba 10 00 00 00 31 c0 0f 05 41 89 c0')
    h('48 83 c6 10 31 c0 0f 05 85 c0'); short('74', 'hw_close')
    h('45 31 c0')
    here('hw_close')
    h('b8 03 00 00 00 0f 05 85 c0'); short('75', 'hw_failed')
    h('44 89 c0 c3')
    here('hw_failed')
    h('31 c0 c3')

    here('hw_path'); p.raw(b'/sys/class/hwmon/hwmon%d\0')
    here('hw_name'); p.raw(b'name\0')
    here('hw_input'); p.raw(b'temp1_input\0')
