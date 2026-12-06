#pragma once

#include "AcDbEntityBaseCLI.h"

namespace MyCAD {
namespace NativeCLI {

    public ref class AcDbDatabaseCLI sealed
    {
    private:
        System::Int64 _nextHandle;
        System::Collections::Generic::List<AcDbEntityCLI^>^ _entities;
        System::Collections::Generic::Dictionary<System::String^, System::String^>^ _documentData;
        System::Collections::Generic::Dictionary<System::String^, System::Collections::Generic::List<AcDbEntityCLI^>^>^ _blocks;

    public:
        AcDbDatabaseCLI();

        property System::Collections::Generic::IReadOnlyList<AcDbEntityCLI^>^ Entities {
            System::Collections::Generic::IReadOnlyList<AcDbEntityCLI^>^ get() { return _entities; }
        }
        property System::Collections::Generic::Dictionary<System::String^, System::String^>^ DocumentData {
            System::Collections::Generic::Dictionary<System::String^, System::String^>^ get() { return _documentData; }
        }

        System::Int64 AddEntity(AcDbEntityCLI^ entity);
        bool EraseEntity(System::Int64 handle);
        AcDbEntityCLI^ FindByHandle(System::Int64 handle);
        void DefineBlock(System::String^ name, System::Collections::Generic::IEnumerable<AcDbEntityCLI^>^ entities);
        bool HasBlock(System::String^ name);
        void Clear();
    };

} // namespace NativeCLI
} // namespace MyCAD
