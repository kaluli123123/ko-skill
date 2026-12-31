const TIME = /^([01]\d|2[0-3]):[0-5]\d$/;
// The only writer of user.quiet: null, or { start, end } in valid HH:MM.
function setQuietHours(user, quiet) {
  if (quiet !== null && !(TIME.test(quiet.start) && TIME.test(quiet.end))) throw new RangeError('quiet hours must be HH:MM');
  user.quiet = quiet && { start: quiet.start, end: quiet.end };
}
module.exports = { setQuietHours };
