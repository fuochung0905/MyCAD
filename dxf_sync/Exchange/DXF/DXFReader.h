#pragma once
#include <string>
#include <vector>
#include <unordered_map>
#include <fstream>
#include <sstream>
#include <iostream>

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief Raw group code and value pair from DXF ASCII stream.
 */
struct DXFGroup {
    int code = 0;
    std::string value;

    int asInt(int defaultVal = 0) const {
        try { return std::stoi(value); } catch (...) { return defaultVal; }
    }

    double asDouble(double defaultVal = 0.0) const {
        try { return std::stod(value); } catch (...) { return defaultVal; }
    }
};

/**
 * @brief Raw DXF Entity containing its group codes and attached XData.
 */
struct RawEntity {
    std::string type; // Group 0
    std::string handle; // Group 5
    std::string layer = "0"; // Group 8
    int color = 256; // Group 62 (256=BYLAYER)
    int trueColor = -1; // Group 420
    std::string linetype = "BYLAYER"; // Group 6
    std::vector<DXFGroup> groups;

    // XData mapped by AppID (e.g. "MYCAD" -> list of (group, value))
    std::unordered_map<std::string, std::vector<DXFGroup>> xdata;

    std::string getXDataString(const std::string& appName, int code = 1000) const {
        auto it = xdata.find(appName);
        if (it != xdata.end()) {
            for (const auto& g : it->second) {
                if (g.code == code) return g.value;
            }
        }
        return "";
    }

    int getXDataInt(const std::string& appName, int code = 1071, int defaultVal = 0) const {
        auto it = xdata.find(appName);
        if (it != xdata.end()) {
            for (const auto& g : it->second) {
                if (g.code == code) return g.asInt(defaultVal);
            }
        }
        return defaultVal;
    }
};

/**
 * @brief Raw Layer definition parsed from TABLES section.
 */
struct RawLayer {
    std::string name;
    int color = 7;
    int trueColor = -1;
    std::string linetype = "Continuous";
    int flags = 0;
};

/**
 * @brief Fast, robust ASCII DXF Parser extracting HEADER, TABLES, and ENTITIES with XData.
 */
class DXFReader {
public:
    std::vector<RawLayer> layers;
    std::vector<RawEntity> entities;
    std::unordered_map<std::string, std::string> headerVars;

    bool parseFile(const std::string& filepath);

private:
    static void trim(std::string& s);
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
