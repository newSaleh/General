#!/usr/bin/env python3
"""
Generates متابعة العادات اليومية.shortcut — a best-effort .shortcut plist.

Get File / Save File actions are left WITHOUT a file bookmark on purpose:
a valid bookmark is opaque binary data the OS generates only when a human
picks a file in the UI, so it cannot be fabricated here. Those ~8 actions
will show as an empty "Select File"/"Choose Destination" placeholder in the
Shortcuts editor — tap each once and pick the matching file described in
README.md section 2. Everything else should be fully wired.

See NOTES.md for a per-action confidence rundown (which parts are solid,
which are best-effort guesses worth a quick visual check on the Mac).
"""
import plistlib
import uuid


def uid():
    return str(uuid.uuid4()).upper()


ACTIONS = []


def add(identifier, params=None, control_flow=None, grouping_id=None, action_uuid=None):
    params = dict(params or {})
    if control_flow is not None:
        params["WFControlFlowMode"] = control_flow
    if grouping_id is not None:
        params["GroupingIdentifier"] = grouping_id
    if action_uuid is not None:
        params["UUID"] = action_uuid
    ACTIONS.append({
        "WFWorkflowActionIdentifier": identifier,
        "WFWorkflowActionParameters": params,
    })


def var_ref(name):
    return {"Value": {"Type": "Variable", "VariableName": name},
            "WFSerializationType": "WFTextTokenAttachment"}


def out_ref(action_uuid):
    return {"Value": {"Type": "ActionOutput", "OutputUUID": action_uuid},
            "WFSerializationType": "WFTextTokenAttachment"}


def tok(parts):
    """Build a WFTextTokenString from a mix of literal strings and
    attachment dicts (var_ref/out_ref). Returns a plain str if there are
    no attachments at all."""
    if all(isinstance(p, str) for p in parts):
        return "".join(parts)
    string = ""
    attachments = {}
    for p in parts:
        if isinstance(p, str):
            string += p
        else:
            start = len(string)
            string += "￼"
            attachments[f"{{{start}, 1}}"] = p["Value"]
    return {
        "Value": {"string": string, "attachmentsByRange": attachments},
        "WFSerializationType": "WFTextTokenString",
    }


# ---------------------------------------------------------------------------
# top-level menu: تسجيل اليوم / إدارة العادات
# ---------------------------------------------------------------------------
G0 = uid()
add("is.workflow.actions.choosefrommenu", {
    "WFControlFlowMode": 0,
    "WFMenuPrompt": "ماذا تريد أن تفعل؟",
    "WFMenuItems": ["تسجيل اليوم", "إدارة العادات"],
}, grouping_id=G0)

# ============================= تسجيل اليوم =================================
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "تسجيل اليوم"}, grouping_id=G0)

# --- date: اليوم / أمس ---
G1 = uid()
add("is.workflow.actions.choosefrommenu", {
    "WFControlFlowMode": 0,
    "WFMenuPrompt": "ما هو اليوم الذي تسجّله؟",
    "WFMenuItems": ["اليوم", "أمس"],
}, grouping_id=G1)

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "اليوم"}, grouping_id=G1)
u_today1 = uid()
add("is.workflow.actions.date", {"WFDateActionMode": "Current Date"}, action_uuid=u_today1)
add("is.workflow.actions.setvariable", {"WFVariableName": "التاريخ_الخام", "WFInput": out_ref(u_today1)})

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "أمس"}, grouping_id=G1)
u_today2 = uid()
add("is.workflow.actions.date", {"WFDateActionMode": "Current Date"}, action_uuid=u_today2)
u_yesterday = uid()
add("is.workflow.actions.adjustdate", {
    "WFInput": out_ref(u_today2),
    "WFAdjustOperation": "Subtract",
    "WFDuration": {"Value": {"Unit": "Days", "Magnitude": 1}, "WFSerializationType": "WFQuantityFieldValue"},
}, action_uuid=u_yesterday)
add("is.workflow.actions.setvariable", {"WFVariableName": "التاريخ_الخام", "WFInput": out_ref(u_yesterday)})

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 2}, grouping_id=G1)

u_fmt = uid()
add("is.workflow.actions.format.date", {
    "WFInput": var_ref("التاريخ_الخام"),
    "WFDateFormat": "Custom",
    "WFCustomDateFormat": "yyyy-MM-dd",
}, action_uuid=u_fmt)
add("is.workflow.actions.setvariable", {"WFVariableName": "التاريخ", "WFInput": out_ref(u_fmt)})

# --- read habits list ---
u_gethabits1 = uid()
add("is.workflow.actions.documentpicker.open", {"WFFileErrorIfNotFound": False}, action_uuid=u_gethabits1)
u_splithabits = uid()
add("is.workflow.actions.text.split", {"WFInput": out_ref(u_gethabits1), "WFTextSeparator": "New Lines"}, action_uuid=u_splithabits)
add("is.workflow.actions.setvariable", {"WFVariableName": "العادات", "WFInput": out_ref(u_splithabits)})

add("is.workflow.actions.setvariable", {"WFVariableName": "عدد_منجز", "WFInput": 0})
add("is.workflow.actions.setvariable", {"WFVariableName": "تفاصيل_الأعمدة", "WFInput": ""})

# --- loop over habits ---
G2 = uid()
add("is.workflow.actions.repeat.each", {"WFControlFlowMode": 0, "WFInput": var_ref("العادات")}, grouping_id=G2)

G3 = uid()
add("is.workflow.actions.choosefrommenu", {
    "WFControlFlowMode": 0,
    "WFMenuPrompt": tok(["هل أنجزت: ", var_ref("Repeat Item"), "؟"]),
    "WFMenuItems": ["نعم", "لا"],
}, grouping_id=G3)

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "نعم"}, grouping_id=G3)
u_calc = uid()
add("is.workflow.actions.math", {"WFInput": var_ref("عدد_منجز"), "WFMathOperand": 1, "WFMathOperation": "+"}, action_uuid=u_calc)
add("is.workflow.actions.setvariable", {"WFVariableName": "عدد_منجز", "WFInput": out_ref(u_calc)})
add("is.workflow.actions.setvariable", {"WFVariableName": "نتيجة_عادة", "WFInput": "نعم"})

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "لا"}, grouping_id=G3)
add("is.workflow.actions.setvariable", {"WFVariableName": "نتيجة_عادة", "WFInput": "لا"})

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 2}, grouping_id=G3)

add("is.workflow.actions.setvariable", {
    "WFVariableName": "تفاصيل_الأعمدة",
    "WFInput": tok([var_ref("تفاصيل_الأعمدة"), ",", var_ref("نتيجة_عادة")]),
})

add("is.workflow.actions.repeat.each", {"WFControlFlowMode": 2}, grouping_id=G2)

# --- percentage ---
u_count = uid()
add("is.workflow.actions.count", {"WFInput": var_ref("العادات"), "WFCountType": "Items"}, action_uuid=u_count)
add("is.workflow.actions.setvariable", {"WFVariableName": "عدد_الكل", "WFInput": out_ref(u_count)})

u_div = uid()
add("is.workflow.actions.math", {"WFInput": var_ref("عدد_منجز"), "WFMathOperand": var_ref("عدد_الكل"), "WFMathOperation": "/"}, action_uuid=u_div)
u_mul = uid()
add("is.workflow.actions.math", {"WFInput": out_ref(u_div), "WFMathOperand": 100, "WFMathOperation": "*"}, action_uuid=u_mul)
u_round = uid()
add("is.workflow.actions.roundnumber", {"WFInput": out_ref(u_mul), "WFRoundMode": "Ceil"}, action_uuid=u_round)
add("is.workflow.actions.setvariable", {"WFVariableName": "النسبة", "WFInput": tok([out_ref(u_round), "%"])})

# --- note ---
u_ask = uid()
add("is.workflow.actions.ask", {
    "WFAskActionPrompt": "أي ملاحظات؟ (اختياري)",
    "WFInputType": "Text",
    "WFAllowsMultilineText": True,
    "WFAskActionDefaultAnswer": "",
}, action_uuid=u_ask)
add("is.workflow.actions.setvariable", {"WFVariableName": "ملاحظات_خام", "WFInput": out_ref(u_ask)})

u_replace = uid()
add("is.workflow.actions.text.replace", {
    "WFReplaceTextFind": "\"",
    "WFReplaceTextReplace": "\"\"",
    "WFInput": var_ref("ملاحظات_خام"),
    "WFReplaceTextCaseSensitive": True,
}, action_uuid=u_replace)
add("is.workflow.actions.setvariable", {"WFVariableName": "ملاحظات_مهرّبة", "WFInput": out_ref(u_replace)})
add("is.workflow.actions.setvariable", {
    "WFVariableName": "ملاحظة_csv",
    "WFInput": tok(["\"", var_ref("ملاحظات_مهرّبة"), "\""]),
})

# --- build csv row ---
add("is.workflow.actions.setvariable", {
    "WFVariableName": "سطر_جديد",
    "WFInput": tok([var_ref("التاريخ"), ",", var_ref("النسبة"), ",", var_ref("ملاحظة_csv"), var_ref("تفاصيل_الأعمدة")]),
})

# --- read/write log file ---
u_getlog = uid()
add("is.workflow.actions.documentpicker.open", {"WFFileErrorIfNotFound": False}, action_uuid=u_getlog)

G4 = uid()
add("is.workflow.actions.conditional", {
    "WFControlFlowMode": 0,
    "WFCondition": 100,  # Has Any Value
    "WFInput": out_ref(u_getlog),
}, grouping_id=G4)
add("is.workflow.actions.setvariable", {
    "WFVariableName": "محتوى_نهائي",
    "WFInput": tok([out_ref(u_getlog), "\n", var_ref("سطر_جديد")]),
})
add("is.workflow.actions.conditional", {"WFControlFlowMode": 1}, grouping_id=G4)
u_combinehabits = uid()
add("is.workflow.actions.text.combine", {"WFInput": var_ref("العادات"), "WFTextSeparator": "Custom", "WFTextCustomSeparator": ","}, action_uuid=u_combinehabits)
add("is.workflow.actions.setvariable", {
    "WFVariableName": "رأس_الجدول",
    "WFInput": tok(["التاريخ,نسبة الإنجاز,ملاحظات,", out_ref(u_combinehabits)]),
})
add("is.workflow.actions.setvariable", {
    "WFVariableName": "محتوى_نهائي",
    "WFInput": tok([var_ref("رأس_الجدول"), "\n", var_ref("سطر_جديد")]),
})
add("is.workflow.actions.conditional", {"WFControlFlowMode": 2}, grouping_id=G4)

add("is.workflow.actions.documentpicker.save", {
    "WFInput": var_ref("محتوى_نهائي"),
    "WFSaveFileOverwrite": True,
    "WFAskWhereToSave": False,
})
add("is.workflow.actions.notification", {
    "WFNotificationActionTitle": "متابعة العادات",
    "WFNotificationActionBody": tok(["تم الحفظ ✅ نسبة الإنجاز: ", var_ref("النسبة")]),
})

# ============================ إدارة العادات =================================
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "إدارة العادات"}, grouping_id=G0)

G5 = uid()
add("is.workflow.actions.choosefrommenu", {
    "WFControlFlowMode": 0,
    "WFMenuPrompt": "ماذا تريد أن تفعل بالعادات؟",
    "WFMenuItems": ["إضافة عادة", "حذف عادة", "عرض العادات الحالية"],
}, grouping_id=G5)

# --- إضافة عادة ---
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "إضافة عادة"}, grouping_id=G5)
u_ask2 = uid()
add("is.workflow.actions.ask", {"WFAskActionPrompt": "اكتب اسم العادة الجديدة", "WFInputType": "Text"}, action_uuid=u_ask2)
add("is.workflow.actions.setvariable", {"WFVariableName": "عادة_جديدة", "WFInput": out_ref(u_ask2)})

u_gethabits2 = uid()
add("is.workflow.actions.documentpicker.open", {"WFFileErrorIfNotFound": False}, action_uuid=u_gethabits2)
G6 = uid()
add("is.workflow.actions.conditional", {"WFControlFlowMode": 0, "WFCondition": 100, "WFInput": out_ref(u_gethabits2)}, grouping_id=G6)
add("is.workflow.actions.setvariable", {
    "WFVariableName": "محتوى_عادات_جديد",
    "WFInput": tok([out_ref(u_gethabits2), "\n", var_ref("عادة_جديدة")]),
})
add("is.workflow.actions.conditional", {"WFControlFlowMode": 1}, grouping_id=G6)
add("is.workflow.actions.setvariable", {"WFVariableName": "محتوى_عادات_جديد", "WFInput": var_ref("عادة_جديدة")})
add("is.workflow.actions.conditional", {"WFControlFlowMode": 2}, grouping_id=G6)

add("is.workflow.actions.documentpicker.save", {
    "WFInput": var_ref("محتوى_عادات_جديد"), "WFSaveFileOverwrite": True, "WFAskWhereToSave": False,
})
add("is.workflow.actions.notification", {
    "WFNotificationActionTitle": "متابعة العادات",
    "WFNotificationActionBody": tok(["تمت إضافة: ", var_ref("عادة_جديدة")]),
})

# --- حذف عادة ---
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "حذف عادة"}, grouping_id=G5)
u_gethabits3 = uid()
add("is.workflow.actions.documentpicker.open", {"WFFileErrorIfNotFound": False}, action_uuid=u_gethabits3)
u_split2 = uid()
add("is.workflow.actions.text.split", {"WFInput": out_ref(u_gethabits3), "WFTextSeparator": "New Lines"}, action_uuid=u_split2)
add("is.workflow.actions.setvariable", {"WFVariableName": "العادات_الحالية", "WFInput": out_ref(u_split2)})

u_choose = uid()
add("is.workflow.actions.choosefromlist", {
    "WFInput": var_ref("العادات_الحالية"),
    "WFChooseFromListActionPrompt": "اختر العادة المراد حذفها",
}, action_uuid=u_choose)
add("is.workflow.actions.setvariable", {"WFVariableName": "عادة_محذوفة", "WFInput": out_ref(u_choose)})

G7 = uid()
add("is.workflow.actions.repeat.each", {"WFControlFlowMode": 0, "WFInput": var_ref("العادات_الحالية")}, grouping_id=G7)
G8 = uid()
add("is.workflow.actions.conditional", {
    "WFControlFlowMode": 0,
    "WFCondition": 5,  # Does Not Equal
    "WFInput": var_ref("Repeat Item"),
    "WFConditionalActionString": var_ref("عادة_محذوفة"),
}, grouping_id=G8)
add("is.workflow.actions.appendvariable", {"WFVariableName": "العادات_المتبقية", "WFInput": var_ref("Repeat Item")})
add("is.workflow.actions.conditional", {"WFControlFlowMode": 2}, grouping_id=G8)
add("is.workflow.actions.repeat.each", {"WFControlFlowMode": 2}, grouping_id=G7)

u_combine2 = uid()
add("is.workflow.actions.text.combine", {"WFInput": var_ref("العادات_المتبقية"), "WFTextSeparator": "New Lines"}, action_uuid=u_combine2)
add("is.workflow.actions.setvariable", {"WFVariableName": "محتوى_عادات_جديد", "WFInput": out_ref(u_combine2)})
add("is.workflow.actions.documentpicker.save", {
    "WFInput": var_ref("محتوى_عادات_جديد"), "WFSaveFileOverwrite": True, "WFAskWhereToSave": False,
})
add("is.workflow.actions.notification", {
    "WFNotificationActionTitle": "متابعة العادات",
    "WFNotificationActionBody": tok(["تم حذف: ", var_ref("عادة_محذوفة")]),
})

# --- عرض العادات الحالية ---
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 1, "WFMenuItemTitle": "عرض العادات الحالية"}, grouping_id=G5)
u_gethabits4 = uid()
add("is.workflow.actions.documentpicker.open", {"WFFileErrorIfNotFound": False}, action_uuid=u_gethabits4)
u_split3 = uid()
add("is.workflow.actions.text.split", {"WFInput": out_ref(u_gethabits4), "WFTextSeparator": "New Lines"}, action_uuid=u_split3)
add("is.workflow.actions.showresult", {"Text": out_ref(u_split3)})

add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 2}, grouping_id=G5)

# end top-level menu
add("is.workflow.actions.choosefrommenu", {"WFControlFlowMode": 2}, grouping_id=G0)

# ---------------------------------------------------------------------------
workflow = {
    "WFWorkflowClientVersion": "900",
    "WFWorkflowMinimumClientVersion": 900,
    "WFWorkflowMinimumClientVersionString": "900",
    "WFWorkflowIcon": {
        "WFWorkflowIconStartColor": 4282601983,
        "WFWorkflowIconGlyphNumber": 61440,
    },
    "WFWorkflowTypes": [],
    "WFWorkflowInputContentItemClasses": [],
    "WFWorkflowImportQuestions": [],
    "WFWorkflowHasOutputFallback": False,
    "WFWorkflowActions": ACTIONS,
}

out_path = "dist/متابعة العادات اليومية.shortcut"
with open(out_path, "wb") as f:
    plistlib.dump(workflow, f, fmt=plistlib.FMT_BINARY)

print(f"wrote {out_path} with {len(ACTIONS)} actions")
