'use strict';
// Ingest helpers shared by every platform parser. Pure: no network or file I/O, so the parsers
// run in Node tests on fixtures/ and in the Cloudflare Worker alike.
// Adapted from draftpocalypse/apps-script/ingest/common.js (IngestError, need).

// A feed we can't trust: wrong shape, a value we can't map, or a bad argument. The job stops and
// alerts; nothing downstream sees the data (never guess).
class IngestError extends Error {
  constructor(code, message, detail) {
    super(code + ': ' + message);
    this.name = 'IngestError';
    this.code = code;
    this.detail = detail === undefined ? null : detail;
  }
}

// Schema check: the value at a dotted path, or IngestError naming the feed and the path.
function need(obj, path, feed) {
  let cur = obj;
  for (const part of path.split('.')) {
    if (cur === null || cur === undefined || !(part in Object(cur))) {
      throw new IngestError('schema', feed + ' payload has no ' + path);
    }
    cur = cur[part];
  }
  return cur;
}

module.exports = { IngestError, need };
