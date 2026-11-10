'use strict';
// Errors the rules engine throws. Plain JS: runs in Node and Apps Script.

// A rule the league hasn't decided yet (docs/RULES.md "BLOCKED (Qn)"). Code never guesses.
class RuleBlocked extends Error {
  constructor(question, detail) {
    super('Rule blocked on ' + question + (detail ? ': ' + detail : ''));
    this.name = 'RuleBlocked';
    this.question = question;
  }
}

// Inputs that break a rule outright (e.g. R-RANK-7: a rostered team missing from the snapshot).
class RuleError extends Error {
  constructor(ruleId, message) {
    super(ruleId + ': ' + message);
    this.name = 'RuleError';
    this.ruleId = ruleId;
  }
}

module.exports = { RuleBlocked, RuleError };
