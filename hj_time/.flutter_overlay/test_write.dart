import 'dart:io';

void main() {
  try {
    final f = File('/home/neurobo/桌面/ObsidianVault/hj_time/.flutter_overlay/bin/cache/lockfile');
    f.writeAsStringSync('test');
    print('dart write OK: ${f.path}');
    print('exists: ${f.existsSync()}');
  } catch (e) {
    print('dart write FAILED: $e');
  }
}
