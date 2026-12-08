import 'package:flutter_test/flutter_test.dart';
import 'package:speakaboo/core/l10n/app_strings.dart';
import 'package:speakaboo/ui/friendly_error.dart';
import 'package:speakaboo/core/api/api_service.dart';

void main() {
  tearDown(() => AppStrings.lang = 'en');

  test('every English string has a Bangla translation', () {
    expect(AppStrings.missingInBangla(), isEmpty);
  });

  test('switches language and falls back to the key for unknown strings', () {
    expect(AppStrings.t('ob.next'), 'Next');
    AppStrings.lang = 'bn';
    expect(AppStrings.t('ob.next'), 'পরবর্তী');
    expect(AppStrings.t('no.such.key'), 'no.such.key');
  });

  test('error messages follow the interface language', () {
    AppStrings.lang = 'bn';
    expect(friendlyMessage(ApiException('x', 503)), AppStrings.t('err.busy'));
    expect(friendlyMessage(StateError('boom')), isNot(contains('boom')));
  });
}
