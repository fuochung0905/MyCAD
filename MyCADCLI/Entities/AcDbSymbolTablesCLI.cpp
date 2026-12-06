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
