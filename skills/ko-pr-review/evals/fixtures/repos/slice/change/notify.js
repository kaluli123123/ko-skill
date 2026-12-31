const DAY = 24 * 60;
function toMinutes(time) {
  const [hours, minutes] = time.split(':').map(Number);
  return hours * 60 + minutes;
}
// Minutes until the quiet period ends, or 0 when `now` is outside it.
function minutesUntilQuietEnd(quiet, now) {
  if (!quiet) return 0;
  const start = toMinutes(quiet.start);
  const end = toMinutes(quiet.end);
  if (start === end) return 0;
  const inside = start < end ? now >= start && now < end : now >= start || now < end;
  return inside ? (end - now + DAY) % DAY : 0;
}
// minuteOfDay(user): minutes since midnight in the user's own time zone.
// schedule(minutes, job): durable queue; runs job after that many minutes.
function createNotifier({ deliver, schedule, minuteOfDay }) {
  return function notify(user, message) {
    if (message.kind === 'security') return deliver(user.id, message);
    const wait = minutesUntilQuietEnd(user.quiet, minuteOfDay(user));
    if (wait > 0) return schedule(wait, () => deliver(user.id, message));
    return deliver(user.id, message);
  };
}
module.exports = { createNotifier };
