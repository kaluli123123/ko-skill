// minuteOfDay(user): minutes since midnight in the user's own time zone.
// schedule(minutes, job): durable queue; runs job after that many minutes.
function createNotifier({ deliver, schedule, minuteOfDay }) {
  return function notify(user, message) {
    return deliver(user.id, message);
  };
}
module.exports = { createNotifier };
