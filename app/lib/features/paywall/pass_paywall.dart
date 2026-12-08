/// The one paywall: IELTS Pass (30 / 60 / 90 days). Shown when a learner hits a daily limit or taps unlock.
///
/// Honest about how payment works today:
///  - sandbox server (development): a test checkout that unlocks immediately;
///  - otherwise: pay by bKash/Nagad to the owner's number, paste the TrxID, and the pass is
///    activated after a quick manual check ("pending review"). Nothing unlocks from a typed ID alone.
/// No countdown timers, no fake discounts.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_strings.dart';
import '../../core/state/auth_provider.dart';
import '../../core/services/analytics_service.dart';
import '../../core/api/api_service.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../ui/friendly_error.dart';

class PassOption {
  final String id;
  final String name;
  final int days;
  final int priceBdt;
  final String description;

  const PassOption({
    required this.id,
    required this.name,
    required this.days,
    required this.priceBdt,
    required this.description,
  });

  factory PassOption.fromJson(Map<String, dynamic> j) => PassOption(
        id: (j['id'] as String?) ?? '',
        name: (j['name'] as String?) ?? '',
        days: (j['duration_days'] as num?)?.toInt() ?? 0,
        priceBdt: (j['price_bdt'] as num?)?.toInt() ?? 0,
        description: (j['description'] as String?) ?? '',
      );
}

class PassPricing {
  final List<PassOption> passes;
  final String recommended;
  final bool sandbox;
  final Map<String, String> manualNumbers;

  const PassPricing({
    required this.passes,
    required this.recommended,
    required this.sandbox,
    required this.manualNumbers,
  });

  factory PassPricing.fromJson(Map<String, dynamic> j) => PassPricing(
        passes: ((j['passes'] as List<dynamic>?) ?? [])
            .map((p) => PassOption.fromJson(p as Map<String, dynamic>))
            .toList(),
        recommended: (j['recommended_pass'] as String?) ?? 'pass_30d',
        sandbox: (j['sandbox_mode'] as bool?) ?? false,
        manualNumbers: ((j['manual_payment'] as Map<String, dynamic>?) ?? {})
            .map((k, v) => MapEntry(k, v.toString())),
      );
}

/// Opens the paywall. [reason] is one plain sentence about why it appeared.
Future<void> showPassPaywall(BuildContext context, {String? reason}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (_) => PassPaywall(reason: reason),
  );
}

class PassPaywall extends StatefulWidget {
  final String? reason;

  const PassPaywall({super.key, this.reason});

  @override
  State<PassPaywall> createState() => _PassPaywallState();
}

class _PassPaywallState extends State<PassPaywall> {
  PassPricing? _pricing;
  Object? _error;
  String _selected = '';
  String _gateway = 'bkash';
  final _trx = TextEditingController();
  bool _busy = false;
  String? _message;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  @override
  void dispose() {
    _trx.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final data = await context.read<ApiService>().getPricing();
      if (!mounted) return;
      final pricing = PassPricing.fromJson(data);
      AnalyticsService().track('paywall_view', {'sandbox': pricing.sandbox});
      setState(() {
        _pricing = pricing;
        _selected = pricing.recommended;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e);
    }
  }

  Future<void> _paySandbox() async {
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    setState(() => _busy = true);
    try {
      final checkout = await api.createCheckout(
        userId: auth.userId,
        gateway: _gateway,
        purpose: _selected,
      );
      await api.verifyPayment(
        paymentId: checkout['payment_id'] as String,
        gateway: _gateway,
        verificationToken: 'sandbox_verified',
      );
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = 'Test pass activated.';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = friendlyMessage(e, context: 'paywall');
      });
    }
  }

  Future<void> _submitTrx() async {
    final id = _trx.text.trim();
    if (id.length < 8) {
      setState(() => _message = AppStrings.t('pw.trx_short'));
      return;
    }
    setState(() => _busy = true);
    try {
      final res = await context.read<ApiService>().submitManualTrxId(trxId: id, gateway: _gateway, purpose: _selected);
      AnalyticsService().track('payment_submitted', {'pass': _selected, 'gateway': _gateway});
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = (res['message'] as String?) ?? 'Submitted. We will check it shortly.';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = friendlyMessage(e, context: 'paywall');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final pricing = _pricing;
    return Padding(
      padding: EdgeInsets.fromLTRB(20, 0, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(AppStrings.t('pw.title'), style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w900)),
            const SizedBox(height: 4),
            Text(
              widget.reason ?? AppStrings.t('pw.default_reason'),
              style: TextStyle(color: c.textSecondary, height: 1.35),
            ),
            const SizedBox(height: 16),
            if (_error != null)
              Column(children: [
                Text(friendlyMessage(_error!, context: 'paywall')),
                TextButton(onPressed: _load, child: const Text('Try again')),
              ])
            else if (pricing == null)
              const Center(child: Padding(padding: EdgeInsets.all(24), child: CircularProgressIndicator()))
            else ...[
              for (final p in pricing.passes)
                Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: BorderSide(color: _selected == p.id ? c.orange : c.textSecondary.withValues(alpha: 0.3), width: 2),
                  ),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(12),
                    onTap: () => setState(() => _selected = p.id),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Row(children: [
                        Icon(_selected == p.id ? Icons.radio_button_checked : Icons.radio_button_off, color: c.orange),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Text('${p.days} ${AppStrings.t('pw.days')}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                            Text(p.description, style: TextStyle(color: c.textSecondary, fontSize: 12.5)),
                          ]),
                        ),
                        Text('${p.priceBdt} BDT', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
                      ]),
                    ),
                  ),
                ),
              const SizedBox(height: 8),
              Wrap(spacing: 8, children: [
                ChoiceChip(label: const Text('bKash'), selected: _gateway == 'bkash', onSelected: (_) => setState(() => _gateway = 'bkash')),
                ChoiceChip(label: const Text('Nagad'), selected: _gateway == 'nagad', onSelected: (_) => setState(() => _gateway = 'nagad')),
              ]),
              const SizedBox(height: 12),
              if (pricing.sandbox)
                FilledButton(
                  onPressed: _busy ? null : _paySandbox,
                  child: Text(_busy ? 'Please wait…' : 'Activate test pass (sandbox)'),
                )
              else if (pricing.manualNumbers[_gateway] != null) ...[
                Text(
                  'Send ${pricing.passes.where((p) => p.id == _selected).map((p) => p.priceBdt).firstOrNull ?? ''} BDT to '
                  '${pricing.manualNumbers[_gateway]} by ${_gateway == 'bkash' ? 'bKash' : 'Nagad'}, then paste the Transaction ID:',
                  style: const TextStyle(height: 1.35),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _trx,
                  textCapitalization: TextCapitalization.characters,
                  decoration: InputDecoration(border: const OutlineInputBorder(), labelText: AppStrings.t('pw.trx_label'), isDense: true),
                ),
                const SizedBox(height: 8),
                FilledButton(onPressed: _busy ? null : _submitTrx, child: Text(_busy ? '…' : AppStrings.t('pw.submit'))),
                const SizedBox(height: 4),
                Text(AppStrings.t('pw.checked_by_hand'),
                    style: TextStyle(color: c.textSecondary, fontSize: 12)),
              ] else
                Text(AppStrings.t('pw.not_on'),
                    style: TextStyle(color: c.textSecondary)),
            ],
            if (_message != null) ...[
              const SizedBox(height: 12),
              Text(_message!, style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerRight,
              child: TextButton(onPressed: () => Navigator.pop(context), child: Text(AppStrings.t('pw.not_now'))),
            ),
          ],
        ),
      ),
    );
  }
}
