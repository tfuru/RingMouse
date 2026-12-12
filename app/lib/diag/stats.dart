/// Counts missing packets from the u16 sequence number (wraps 65535 -> 0).
class SeqTracker {
  int? _last;
  int packets = 0;
  int gapEvents = 0;
  int missing = 0;

  void add(int seq) {
    packets++;
    final last = _last;
    if (last != null) {
      final expected = (last + 1) & 0xFFFF;
      if (seq != expected) {
        gapEvents++;
        missing += (seq - expected) & 0xFFFF;
      }
    }
    _last = seq;
  }

  void reset() {
    _last = null;
    packets = 0;
    gapEvents = 0;
    missing = 0;
  }
}

/// Average rate over one measurement window.
class RateCounter {
  int? _startMs;
  int _count = 0;

  int get count => _count;

  void start(int nowMs) {
    _startMs = nowMs;
    _count = 0;
  }

  void add() {
    _count++;
  }

  double hz(int nowMs) {
    final start = _startMs;
    if (start == null) {
      return 0;
    }
    final elapsed = nowMs - start;
    if (elapsed <= 0) {
      return 0;
    }
    return _count * 1000 / elapsed;
  }
}

/// Rate over the last [windowMs] (for the live display).
class SlidingRate {
  SlidingRate({this.windowMs = 1000});

  final int windowMs;
  final List<int> _times = [];

  void add(int nowMs) {
    _times.add(nowMs);
    _trim(nowMs);
  }

  double hz(int nowMs) {
    _trim(nowMs);
    return _times.length * 1000 / windowMs;
  }

  void _trim(int nowMs) {
    while (_times.isNotEmpty && nowMs - _times.first > windowMs) {
      _times.removeAt(0);
    }
  }
}
