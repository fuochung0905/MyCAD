#pragma once

#include "AcDbEntityBaseCLI.h"
#include "AcDbSymbolTablesCLI.h"

namespace MyCAD {
namespace NativeCLI {

    ref class AcDbDatabaseCLI;

    public ref class AcDbTransactionCLI sealed : public System::IDisposable
    {
    private:
        AcDbDatabaseCLI^ _db;
        int _startCount;
        bool _committed;
        bool _disposed;
    public:
        AcDbTransactionCLI(AcDbDatabaseCLI^ db);
        void Commit();
        void Abort();
        ~AcDbTransactionCLI();
    };

    public ref class AcDbDatabaseCLI sealed
    {
    private:
        System::Int64 _nextHandle;
        System::Collections::Generic::List<AcDbEntityCLI^>^ _entities;
        System::Collections::Generic::Dictionary<System::String^, System::String^>^ _documentData;
        System::Collections::Generic::Dictionary<System::String^, System::Collections::Generic::List<AcDbEntityCLI^>^>^ _blocks;
        System::Collections::Generic::Dictionary<System::String^, System::Object^>^ _sysVars;

        AcDbLayerTableCLI^ _layerTable;
        AcDbBlockTableCLI^ _blockTable;
        AcDbLinetypeTableCLI^ _linetypeTable;
        AcDbTextStyleTableCLI^ _textStyleTable;
        AcDbDimStyleTableCLI^ _dimStyleTable;
        AcDbViewTableCLI^ _viewTable;
        AcDbViewportTableCLI^ _viewportTable;
        AcDbUcsTableCLI^ _ucsTable;
        AcDbRegAppTableCLI^ _regAppTable;
        AcDbDictionaryCLI^ _nod;

    internal:
        void RollbackEntitiesToCount(int count);

    public:
        AcDbDatabaseCLI();

        property System::Collections::Generic::IReadOnlyList<AcDbEntityCLI^>^ Entities {
            System::Collections::Generic::IReadOnlyList<AcDbEntityCLI^>^ get() { return _entities; }
        }
        property System::Collections::Generic::Dictionary<System::String^, System::String^>^ DocumentData {
            System::Collections::Generic::Dictionary<System::String^, System::String^>^ get() { return _documentData; }
        }

        // 9 Symbol Tables chuan AutoCAD
        property AcDbLayerTableCLI^ LayerTable { AcDbLayerTableCLI^ get() { return _layerTable; } }
        property AcDbBlockTableCLI^ BlockTable { AcDbBlockTableCLI^ get() { return _blockTable; } }
        property AcDbLinetypeTableCLI^ LinetypeTable { AcDbLinetypeTableCLI^ get() { return _linetypeTable; } }
        property AcDbTextStyleTableCLI^ TextStyleTable { AcDbTextStyleTableCLI^ get() { return _textStyleTable; } }
        property AcDbDimStyleTableCLI^ DimStyleTable { AcDbDimStyleTableCLI^ get() { return _dimStyleTable; } }
        property AcDbViewTableCLI^ ViewTable { AcDbViewTableCLI^ get() { return _viewTable; } }
        property AcDbViewportTableCLI^ ViewportTable { AcDbViewportTableCLI^ get() { return _viewportTable; } }
        property AcDbUcsTableCLI^ UcsTable { AcDbUcsTableCLI^ get() { return _ucsTable; } }
        property AcDbRegAppTableCLI^ RegAppTable { AcDbRegAppTableCLI^ get() { return _regAppTable; } }

        // Named Objects Dictionary (ACAD_GROUP, ACAD_LAYOUT, ACAD_VISUALSTYLE, ...)
        property AcDbDictionaryCLI^ NamedObjectsDictionary { AcDbDictionaryCLI^ get() { return _nod; } }

        // System Variables (CLAYER, CECOLOR, CELTYPE, OSMODE, ORTHOMODE, GRIDMODE, SNAPMODE, PICKADD, LTSCALE)
        property System::String^ Clayer {
            System::String^ get();
            void set(System::String^ value);
        }
        System::Object^ GetSysVar(System::String^ name);
        void SetSysVar(System::String^ name, System::Object^ value);

        AcDbTransactionCLI^ StartTransaction();

        System::Int64 AddEntity(AcDbEntityCLI^ entity);
        bool EraseEntity(System::Int64 handle);
        AcDbEntityCLI^ FindByHandle(System::Int64 handle);
        void DefineBlock(System::String^ name, System::Collections::Generic::IEnumerable<AcDbEntityCLI^>^ entities);
        bool HasBlock(System::String^ name);
        void Clear();
    };

} // namespace NativeCLI
} // namespace MyCAD
