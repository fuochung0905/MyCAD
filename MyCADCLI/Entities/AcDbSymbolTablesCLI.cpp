#include "AcDbSymbolTablesCLI.h"

using namespace System;
using namespace System::Collections::Generic;

namespace MyCAD {
namespace NativeCLI {

    AcDbLayerTableRecordCLI::AcDbLayerTableRecordCLI(String^ name, int colorIndex)
    {
        Name = name;
        ColorIndex = colorIndex;
        IsFrozen = false;
        IsOff = false;
        IsLocked = false;
        LinetypeName = "Continuous";
        LineWeight = -3; // ByDefault
        IsPlottable = true;
        Transparency = 0;
    }

    AcDbLayerTableCLI::AcDbLayerTableCLI()
    {
        _layers = gcnew Dictionary<String^, AcDbLayerTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbLayerTableRecordCLI("0", 7));
    }

    bool AcDbLayerTableCLI::Has(String^ name)
    {
        return !String::IsNullOrEmpty(name) && _layers->ContainsKey(name);
    }

    AcDbLayerTableRecordCLI^ AcDbLayerTableCLI::GetAt(String^ name)
    {
        AcDbLayerTableRecordCLI^ rec = nullptr;
        if (!String::IsNullOrEmpty(name)) _layers->TryGetValue(name, rec);
        return rec;
    }

    bool AcDbLayerTableCLI::Add(AcDbLayerTableRecordCLI^ record)
    {
        if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false;
        _layers[record->Name] = record;
        return true;
    }

    AcDbLinetypeTableRecordCLI::AcDbLinetypeTableRecordCLI(String^ name)
    {
        Name = name;
        PatternLength = 0.0;
        Dashes = gcnew List<double>();
    }

    AcDbTextStyleTableRecordCLI::AcDbTextStyleTableRecordCLI(String^ name)
    {
        Name = name;
        FileName = "txt.shx";
        BigFontFileName = "";
        TextSize = 0.0;
        XScale = 1.0;
        ObliquingAngle = 0.0;
    }

    AcDbDimStyleTableRecordCLI::AcDbDimStyleTableRecordCLI(String^ name)
    {
        Name = name;
        Dimtxt = 2.5;
        Dimasz = 2.5;
        Dimscale = 1.0;
    }

    AcDbBlockTableRecordCLI::AcDbBlockTableRecordCLI(String^ name)
    {
        Name = name;
        IsLayout = name != nullptr && (name->Equals("*Model_Space", StringComparison::OrdinalIgnoreCase) ||
                                      name->StartsWith("*Paper_Space", StringComparison::OrdinalIgnoreCase));
        Entities = gcnew List<AcDbEntityCLI^>();
    }
    AcDbBlockTableCLI::AcDbBlockTableCLI()
    {
        _blocks = gcnew Dictionary<String^, AcDbBlockTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbBlockTableRecordCLI("*Model_Space"));
        Add(gcnew AcDbBlockTableRecordCLI("*Paper_Space"));
    }
    bool AcDbBlockTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _blocks->ContainsKey(name); }
    AcDbBlockTableRecordCLI^ AcDbBlockTableCLI::GetAt(String^ name) { AcDbBlockTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _blocks->TryGetValue(name, r); return r; }
    bool AcDbBlockTableCLI::Add(AcDbBlockTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _blocks[record->Name] = record; return true; }

    AcDbLinetypeTableCLI::AcDbLinetypeTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbLinetypeTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbLinetypeTableRecordCLI("Continuous"));
        Add(gcnew AcDbLinetypeTableRecordCLI("ByLayer"));
        Add(gcnew AcDbLinetypeTableRecordCLI("ByBlock"));
        auto dashed = gcnew AcDbLinetypeTableRecordCLI("DASHED");
        dashed->PatternLength = 0.75; dashed->Dashes->Add(0.5); dashed->Dashes->Add(-0.25);
        Add(dashed);
        auto center = gcnew AcDbLinetypeTableRecordCLI("CENTER");
        center->PatternLength = 2.0; center->Dashes->Add(1.25); center->Dashes->Add(-0.25); center->Dashes->Add(0.25); center->Dashes->Add(-0.25);
        Add(center);
    }
    bool AcDbLinetypeTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbLinetypeTableRecordCLI^ AcDbLinetypeTableCLI::GetAt(String^ name) { AcDbLinetypeTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbLinetypeTableCLI::Add(AcDbLinetypeTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbTextStyleTableCLI::AcDbTextStyleTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbTextStyleTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbTextStyleTableRecordCLI("Standard"));
    }
    bool AcDbTextStyleTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbTextStyleTableRecordCLI^ AcDbTextStyleTableCLI::GetAt(String^ name) { AcDbTextStyleTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbTextStyleTableCLI::Add(AcDbTextStyleTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbDimStyleTableCLI::AcDbDimStyleTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbDimStyleTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbDimStyleTableRecordCLI("Standard"));
        Add(gcnew AcDbDimStyleTableRecordCLI("ISO-25"));
    }
    bool AcDbDimStyleTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbDimStyleTableRecordCLI^ AcDbDimStyleTableCLI::GetAt(String^ name) { AcDbDimStyleTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbDimStyleTableCLI::Add(AcDbDimStyleTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbViewTableRecordCLI::AcDbViewTableRecordCLI(String^ name)
    {
        Name = name;
        Target = Vec3CLI();
        ViewDirection = Vec3CLI(); ViewDirection.Z = 1.0f;
        Width = 200.0; Height = 200.0; LensLength = 50.0; PerspectiveEnabled = false;
    }
    AcDbViewTableCLI::AcDbViewTableCLI() { _items = gcnew Dictionary<String^, AcDbViewTableRecordCLI^>(StringComparer::OrdinalIgnoreCase); }
    bool AcDbViewTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbViewTableRecordCLI^ AcDbViewTableCLI::GetAt(String^ name) { AcDbViewTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbViewTableCLI::Add(AcDbViewTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbViewportTableRecordCLI::AcDbViewportTableRecordCLI(String^ name)
    {
        Name = name;
        Target = Vec3CLI();
        ViewDirection = Vec3CLI(); ViewDirection.X = 1.0f; ViewDirection.Y = -1.0f; ViewDirection.Z = 1.0f;
        Height = 200.0; GridEnabled = true; SnapEnabled = false;
    }
    AcDbViewportTableCLI::AcDbViewportTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbViewportTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbViewportTableRecordCLI("*ACTIVE"));
    }
    bool AcDbViewportTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbViewportTableRecordCLI^ AcDbViewportTableCLI::GetAt(String^ name) { AcDbViewportTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbViewportTableCLI::Add(AcDbViewportTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbUcsTableRecordCLI::AcDbUcsTableRecordCLI(String^ name)
    {
        Name = name;
        Origin = Vec3CLI();
        XAxis = Vec3CLI(); XAxis.X = 1.0f;
        YAxis = Vec3CLI(); YAxis.Y = 1.0f;
    }
    AcDbUcsTableCLI::AcDbUcsTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbUcsTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbUcsTableRecordCLI("WCS"));
    }
    bool AcDbUcsTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbUcsTableRecordCLI^ AcDbUcsTableCLI::GetAt(String^ name) { AcDbUcsTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbUcsTableCLI::Add(AcDbUcsTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbRegAppTableRecordCLI::AcDbRegAppTableRecordCLI(String^ name) { Name = name; }
    AcDbRegAppTableCLI::AcDbRegAppTableCLI()
    {
        _items = gcnew Dictionary<String^, AcDbRegAppTableRecordCLI^>(StringComparer::OrdinalIgnoreCase);
        Add(gcnew AcDbRegAppTableRecordCLI("ACAD"));
    }
    bool AcDbRegAppTableCLI::Has(String^ name) { return !String::IsNullOrEmpty(name) && _items->ContainsKey(name); }
    AcDbRegAppTableRecordCLI^ AcDbRegAppTableCLI::GetAt(String^ name) { AcDbRegAppTableRecordCLI^ r = nullptr; if (!String::IsNullOrEmpty(name)) _items->TryGetValue(name, r); return r; }
    bool AcDbRegAppTableCLI::Add(AcDbRegAppTableRecordCLI^ record) { if (record == nullptr || String::IsNullOrEmpty(record->Name)) return false; _items[record->Name] = record; return true; }

    AcDbLayoutCLI::AcDbLayoutCLI(String^ name, int tabOrder)
    {
        LayoutName = name;
        TabOrder = tabOrder;
        BlockTableRecordName = tabOrder == 0 ? "*Model_Space" : ("*Paper_Space" + (tabOrder > 1 ? (tabOrder - 1).ToString() : ""));
        PlotPaperWidth = 297.0;
        PlotPaperHeight = 210.0;
    }

    AcDbDictionaryCLI::AcDbDictionaryCLI()
    {
        _entries = gcnew Dictionary<String^, AcDbObjectCLI^>(StringComparer::OrdinalIgnoreCase);
    }

    bool AcDbDictionaryCLI::Has(String^ key)
    {
        return !String::IsNullOrEmpty(key) && _entries->ContainsKey(key);
    }

    AcDbObjectCLI^ AcDbDictionaryCLI::GetAt(String^ key)
    {
        AcDbObjectCLI^ obj = nullptr;
        if (!String::IsNullOrEmpty(key)) _entries->TryGetValue(key, obj);
        return obj;
    }

    bool AcDbDictionaryCLI::SetAt(String^ key, AcDbObjectCLI^ obj)
    {
        if (String::IsNullOrEmpty(key) || obj == nullptr) return false;
        _entries[key] = obj;
        return true;
    }

    bool AcDbDictionaryCLI::Remove(String^ key)
    {
        return !String::IsNullOrEmpty(key) && _entries->Remove(key);
    }

    AcDbXrecordCLI::AcDbXrecordCLI()
    {
        RbChain = gcnew List<KeyValuePair<int, String^>>();
    }

    void AcDbXrecordCLI::SetFromRbChain(IEnumerable<KeyValuePair<int, String^>>^ chain)
    {
        RbChain->Clear();
        if (chain == nullptr) return;
        for each (KeyValuePair<int, String^> kv in chain) RbChain->Add(kv);
    }

    AcDbGroupCLI::AcDbGroupCLI(String^ name)
    {
        Name = name;
        _entityIds = gcnew List<System::Int64>();
    }

    IReadOnlyList<System::Int64>^ AcDbGroupCLI::AllEntityIds::get()
    {
        return _entityIds->AsReadOnly();
    }

    void AcDbGroupCLI::Append(System::Int64 entityId)
    {
        if (!_entityIds->Contains(entityId)) _entityIds->Add(entityId);
    }

    bool AcDbGroupCLI::Remove(System::Int64 entityId)
    {
        return _entityIds->Remove(entityId);
    }

    bool AcDbGroupCLI::Has(System::Int64 entityId)
    {
        return _entityIds->Contains(entityId);
    }

} // namespace NativeCLI
} // namespace MyCAD
