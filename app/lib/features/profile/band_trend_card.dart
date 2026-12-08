/// Per-skill band estimate trend (Speaking, Writing) from real AI marks.
///
/// Shows an honest empty state until the learner has at least one mark, and only calls a change
/// a "trend" once there are two.
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../data/models/course_models.dart';
import '../../core/api/api_service.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../ui/friendly_error.dart';
import '../../ui/kit/kit.dart';

/// Share text for the best real improvement, or null when there is nothing honest to brag about yet.
String? buildShareText(BandTrend t) {
  String? best;
  double bestGain = 0;
  for (final entry in {'Speaking': t.speaking, 'Writing': t.writing}.entries) {
    final tr = entry.value;
    final gain = tr.change ?? 0;
    if (gain > bestGain && tr.bands.length >= 2) {
      bestGain = gain;
      best = 'My IELTS ${entry.key} estimate went from ${tr.bands.first.toStringAsFixed(1)} to '
          '${tr.latest!.toStringAsFixed(1)} on Speakaboo '
          '(AI estimate, not an official score). Practise with me!';
    }
  }
  return best;
}

class BandTrendCard extends StatefulWidget {
  const BandTrendCard({super.key});

  @override
  State<BandTrendCard> createState() => _BandTrendCardState();
}

class _BandTrendCardState extends State<BandTrendCard> {
  BandTrend? _trend;
  Object? _error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    try {
      final t = await context.read<ApiService>().getBandTrend();
      if (!mounted) return;
      setState(() {
        _trend = t;
        _error = null;
      });
    } catch (e) {
      debugPrint('[BandTrendCard] $e');
      if (!mounted) return;
      setState(() => _error = e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return StickerCard(
      backgroundColor: c.surface,
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Your band estimates', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
          const SizedBox(height: 2),
          Text('From AI marking. Not an official IELTS score.',
              style: TextStyle(color: c.textSecondary, fontSize: 12)),
          const SizedBox(height: 12),
          if (_error != null)
            Text(friendlyMessage(_error!, context: 'band trend'), style: TextStyle(color: c.textSecondary))
          else if (_trend == null)
            const SizedBox(height: 40, child: Center(child: CircularProgressIndicator(strokeWidth: 2)))
          else ...[
            _SkillRow(label: 'Speaking', trend: _trend!.speaking),
            const SizedBox(height: 12),
            _SkillRow(label: 'Writing', trend: _trend!.writing),
            if (buildShareText(_trend!) != null) ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: () async {
                    final messenger = ScaffoldMessenger.of(context);
                    await Clipboard.setData(ClipboardData(text: buildShareText(_trend!)!));
                    messenger.showSnackBar(const SnackBar(content: Text('Copied. Paste it in Messenger or Facebook.')));
                  },
                  icon: const Icon(Icons.ios_share_rounded, size: 18),
                  label: const Text('Copy to share'),
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }
}

class _SkillRow extends StatelessWidget {
  final String label;
  final SkillTrend trend;

  const _SkillRow({required this.label, required this.trend});

  String _caption() {
    if (trend.latest == null) return 'No marks yet';
    final change = trend.change;
    if (change == null) return 'First mark. Do another to see a trend';
    if (change == 0) return 'Steady since your first mark';
    return '${change > 0 ? '+' : ''}${change.toStringAsFixed(1)} since your first mark';
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Row(
      children: [
        SizedBox(
          width: 82,
          child: Text(label, style: const TextStyle(fontWeight: FontWeight.w700)),
        ),
        SizedBox(
          width: 90,
          height: 36,
          child: CustomPaint(painter: SparklinePainter(trend.bands, c.orange, c.textSecondary)),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(trend.latest == null ? '—' : trend.latest!.toStringAsFixed(1),
                  style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 20)),
              Text(_caption(), style: TextStyle(color: c.textSecondary, fontSize: 12)),
            ],
          ),
        ),
      ],
    );
  }
}

/// Minimal line chart of band values on a fixed 3-9 scale so a flat line really means flat.
class SparklinePainter extends CustomPainter {
  final List<double> values;
  final Color line;
  final Color baseline;

  SparklinePainter(this.values, this.line, this.baseline);

  @override
  void paint(Canvas canvas, Size size) {
    final base = Paint()
      ..color = baseline.withValues(alpha: 0.35)
      ..strokeWidth = 1;
    canvas.drawLine(Offset(0, size.height - 1), Offset(size.width, size.height - 1), base);
    if (values.isEmpty) return;
    const lo = 3.0, hi = 9.0;
    double y(double v) => size.height - 4 - ((v.clamp(lo, hi) - lo) / (hi - lo)) * (size.height - 8);
    final dot = Paint()..color = line;
    if (values.length == 1) {
      canvas.drawCircle(Offset(size.width / 2, y(values.first)), 4, dot);
      return;
    }
    final path = Path();
    for (var i = 0; i < values.length; i++) {
      final x = 4 + i * (size.width - 8) / (values.length - 1);
      if (i == 0) {
        path.moveTo(x, y(values[i]));
      } else {
        path.lineTo(x, y(values[i]));
      }
    }
    canvas.drawPath(
      path,
      Paint()
        ..color = line
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
    canvas.drawCircle(Offset(size.width - 4, y(values.last)), 4, dot);
  }

  @override
  bool shouldRepaint(SparklinePainter old) => old.values != values || old.line != line;
}
