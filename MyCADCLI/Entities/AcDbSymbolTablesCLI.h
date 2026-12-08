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
        property System::String^ LinetypeName;
        property int LineWeight;
        property bool IsPlottable;
        property int Transparency;

        AcDbLayerTableRecordCLI(System::String^ name, int colorIndex);
    };

    public ref class AcDbLayerTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbLayerTableRecordCLI^>^ _layers;

    public:
        AcDbLayerTableCLI();
        property System::Collections::Generic::IEnumerable<System::String^>^ Names {
            System::Collections::Generic::IEnumerable<System::String^>^ get() { return _layers->Keys; }
        }
        bool Has(System::String^ name);
        AcDbLayerTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbLayerTableRecordCLI^ record);
    };

    public ref class AcDbBlockTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property bool IsLayout;
        property System::Collections::Generic::List<AcDbEntityCLI^>^ Entities;
        AcDbBlockTableRecordCLI(System::String^ name);
    };

    public ref class AcDbBlockTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbBlockTableRecordCLI^>^ _blocks;
    public:
        AcDbBlockTableCLI();
        property System::Collections::Generic::IEnumerable<System::String^>^ Names {
            System::Collections::Generic::IEnumerable<System::String^>^ get() { return _blocks->Keys; }
        }
        bool Has(System::String^ name);
        AcDbBlockTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbBlockTableRecordCLI^ record);
    };

    public ref class AcDbLinetypeTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property double PatternLength;
        property System::Collections::Generic::List<double>^ Dashes;

        AcDbLinetypeTableRecordCLI(System::String^ name);
    };

    public ref class AcDbLinetypeTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbLinetypeTableRecordCLI^>^ _items;
    public:
        AcDbLinetypeTableCLI();
        bool Has(System::String^ name);
        AcDbLinetypeTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbLinetypeTableRecordCLI^ record);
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

    public ref class AcDbTextStyleTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbTextStyleTableRecordCLI^>^ _items;
    public:
        AcDbTextStyleTableCLI();
        bool Has(System::String^ name);
        AcDbTextStyleTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbTextStyleTableRecordCLI^ record);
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

    public ref class AcDbDimStyleTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbDimStyleTableRecordCLI^>^ _items;
    public:
        AcDbDimStyleTableCLI();
        bool Has(System::String^ name);
        AcDbDimStyleTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbDimStyleTableRecordCLI^ record);
    };

    public ref class AcDbViewTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property Vec3CLI Target;
        property Vec3CLI ViewDirection;
        property double Width;
        property double Height;
        property double LensLength;
        property bool PerspectiveEnabled;
        AcDbViewTableRecordCLI(System::String^ name);
    };

    public ref class AcDbViewTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbViewTableRecordCLI^>^ _items;
    public:
        AcDbViewTableCLI();
        bool Has(System::String^ name);
        AcDbViewTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbViewTableRecordCLI^ record);
    };

    public ref class AcDbViewportTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property Vec3CLI Target;
        property Vec3CLI ViewDirection;
        property double Height;
        property bool GridEnabled;
        property bool SnapEnabled;
        AcDbViewportTableRecordCLI(System::String^ name);
    };

    public ref class AcDbViewportTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbViewportTableRecordCLI^>^ _items;
    public:
        AcDbViewportTableCLI();
        bool Has(System::String^ name);
        AcDbViewportTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbViewportTableRecordCLI^ record);
    };

    public ref class AcDbUcsTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        property Vec3CLI Origin;
        property Vec3CLI XAxis;
        property Vec3CLI YAxis;
        AcDbUcsTableRecordCLI(System::String^ name);
    };

    public ref class AcDbUcsTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbUcsTableRecordCLI^>^ _items;
    public:
        AcDbUcsTableCLI();
        bool Has(System::String^ name);
        AcDbUcsTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbUcsTableRecordCLI^ record);
    };

    public ref class AcDbRegAppTableRecordCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ Name;
        AcDbRegAppTableRecordCLI(System::String^ name);
    };

    public ref class AcDbRegAppTableCLI sealed : public AcDbObjectCLI
    {
    private:
        System::Collections::Generic::Dictionary<System::String^, AcDbRegAppTableRecordCLI^>^ _items;
    public:
        AcDbRegAppTableCLI();
        bool Has(System::String^ name);
        AcDbRegAppTableRecordCLI^ GetAt(System::String^ name);
        bool Add(AcDbRegAppTableRecordCLI^ record);
    };

    public ref class AcDbLayoutCLI sealed : public AcDbObjectCLI
    {
    public:
        property System::String^ LayoutName;
        property int TabOrder;
        property System::String^ BlockTableRecordName;
        property double PlotPaperWidth;
        property double PlotPaperHeight;
        AcDbLayoutCLI(System::String^ name, int tabOrder);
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
