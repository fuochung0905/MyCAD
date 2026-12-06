#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbLayerTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property bool IsFrozen;
        property bool IsOff;
        property bool IsLocked;
        property int ColorIndex;

        AcDbLayerTableRecordCLI(System::String^ name, int colorIndex);
    };

    public ref class AcDbLayerTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbLayerTableRecordCLI^>^ _layers;

    public:
        AcDbLayerTableCLI();
        bool Has(System::String^ name);
        AcDbLayerTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbLayerTableRecordCLI^ record);
    };

    public ref class AcDbLinetypeTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property double PatternLength;
        property System::Collections::Generic::List<double>^ Dashes;

        AcDbLinetypeTableRecordCLI(System::String^ name);
    };

    public ref class AcDbTextStyleTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property System::String^ FileName;
        property System::String^ BigFontFileName;
        property double TextSize;
        property double XScale;
        property double ObliquingAngle;

        AcDbTextStyleTableRecordCLI(System::String^ name);
    };

    public ref class AcDbDimStyleTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property double Dimtxt;
        property double Dimasz;
        property double Dimscale;

        AcDbDimStyleTableRecordCLI(System::String^ name);
    };

    public ref class AcDbDictionaryCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbObjectCLI^>^ _entries;

    public:
        AcDbDictionaryCLI();
        bool Has(System::String^ key);
        AcDbObjectCLI^ GetAt(System::String^ key);
        bool SetAt(System::String^ key, AcDbObjectCLI^ obj);
        bool Remove(System::String^ key);
    };

    public ref class AcDbXrecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::Collections::Generic::List<System::Collections::Generic::KeyValuePair<int, System::String^>>^ RbChain;
        AcDbXrecordCLI();
        void SetFromRbChain(System::Collections::Generic::IEnumerable<System::Collections::Generic::KeyValuePair<int, System::String^>>^ chain);
    };

    public ref class AcDbGroupCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::List<System::Int64>^ _entityIds;

    public:
        property System::String^ Name;
        property System::Collections::Generic::IReadOnlyList<System::Int64>^ AllEntityIds {
            System::Collections::Generic::IReadOnlyList<System::Int64>^ get();
        }

        AcDbGroupCLI(System::String^ name);
        void Append(System::Int64 entityId);
        bool Remove(System::Int64 entityId);
        bool Has(System::Int64 entityId);
    };

} // namespace NativeCLI
} // namespace MyCAD
