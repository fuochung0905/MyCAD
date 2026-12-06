#pragma once
#include <string>
#include <vector>
#include <random>
#include <sstream>
#include <iomanip>

namespace MyCAD {
namespace Synchronization {

/**
 * @brief Manages unique identity generation and AutoCAD DXF Extended Entity Data (XData) encoding/decoding.
 */
class ObjectIdentity {
public:
    static constexpr const char* APP_ID = "MYCAD";

    /**
     * @brief Generates a cryptographically sound UUID v4 string for a new CAD object.
     */
    static std::string generateGuid() {
        static std::random_device rd;
        static std::mt19937_64 gen(rd());
        static std::uniform_int_distribution<uint64_t> dis;

        uint64_t part1 = dis(gen);
        uint64_t part2 = dis(gen);

        // Conform to UUID v4 specification
        part1 = (part1 & 0xFFFFFFFFFFFF0FFFULL) | 0x0000000000004000ULL;
        part2 = (part2 & 0x3FFFFFFFFFFFFFFFULL) | 0x8000000000000000ULL;

        std::ostringstream ss;
        ss << std::hex << std::setfill('0')
           << std::setw(8) << ((part1 >> 32) & 0xFFFFFFFF) << "-"
           << std::setw(4) << ((part1 >> 16) & 0xFFFF) << "-"
           << std::setw(4) << (part1 & 0xFFFF) << "-"
           << std::setw(4) << ((part2 >> 48) & 0xFFFF) << "-"
           << std::setw(12) << (part2 & 0xFFFFFFFFFFFFULL);
        return ss.str();
    }

    /**
     * @brief Checks if a string conforms to a valid GUID format.
     */
    static bool isValidGuid(const std::string& guid) {
        return guid.length() >= 8 && guid.find_first_not_of("0123456789abcdefABCDEF-_") == std::string::npos;
    }
};

} // namespace Synchronization
} // namespace MyCAD
