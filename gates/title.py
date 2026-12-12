"""Shared by PIXEL's gates: leave the title screen (step 8+) with START, buttons only. No-op on ROMs without `on_title`."""
def skip_title(pb, syms, sound=False):
    if 'on_title' not in syms:
        return
    for _ in range(40):
        if not pb.memory[syms['on_title']]:
            pb.tick(20, False, sound) if sound else pb.tick(20, False)
            return
        pb.button_press('start'); pb.tick(4, False); pb.button_release('start'); pb.tick(20, False)
    raise SystemExit('GATE FAIL could not leave the title screen with START')
