/// Lost energy is rated capacity times the capacity factor times the offline hours.
/// The caller supplies every number. No tariff and no capacity factor are assumed.
const String downtimeMissing =
    'Enter capacity, offline hours, capacity factor, and price. No loss is calculated.';

class DowntimeLoss {
  const DowntimeLoss({required this.lostKwh, required this.lostRevenue});

  final double lostKwh;
  final double lostRevenue;
}

double? _positive(String raw) {
  final value = double.tryParse(raw.trim());
  if (value == null || value <= 0 || !value.isFinite) return null;
  return value;
}

DowntimeLoss? downtimeLoss({
  required String capacityMw,
  required String hours,
  required String capacityFactor,
  required String pricePerKwh,
}) {
  final mw = _positive(capacityMw);
  final offlineHours = _positive(hours);
  final factor = _positive(capacityFactor);
  final price = _positive(pricePerKwh);
  if (mw == null || offlineHours == null || factor == null || price == null) {
    return null;
  }
  if (factor > 1) return null;
  final lostKwh = mw * 1000 * factor * offlineHours;
  return DowntimeLoss(lostKwh: lostKwh, lostRevenue: lostKwh * price);
}

String _amount(double value) {
  if ((value - value.roundToDouble()).abs() < 1e-9) return value.round().toString();
  return value.toStringAsFixed(2);
}

String downtimeLossText({
  required String capacityMw,
  required String hours,
  required String capacityFactor,
  required String pricePerKwh,
}) {
  final loss = downtimeLoss(
    capacityMw: capacityMw,
    hours: hours,
    capacityFactor: capacityFactor,
    pricePerKwh: pricePerKwh,
  );
  if (loss == null) return downtimeMissing;
  return 'Lost energy ${_amount(loss.lostKwh)} kWh. Lost revenue ${_amount(loss.lostRevenue)}.';
}
