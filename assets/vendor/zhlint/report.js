// Only the enum is required by the parser and tokens. No logger or terminal dependencies.
export var ValidationTarget;
(function (ValidationTarget) {
    ValidationTarget["VALUE"] = "value";
    ValidationTarget["START_VALUE"] = "startValue";
    ValidationTarget["END_VALUE"] = "endValue";
    ValidationTarget["SPACE_AFTER"] = "spaceAfter";
    ValidationTarget["INNER_SPACE_BEFORE"] = "innerSpaceBefore";
})(ValidationTarget || (ValidationTarget = {}));
