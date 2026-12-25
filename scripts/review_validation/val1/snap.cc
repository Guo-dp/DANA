#include <set>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "base_hnsw/hnswlib.h"
#include "data_wrapper.h"
#include "dsg.h"
#include "dynamic_multi_dsg.h"
#include "filter_query.h"

namespace {

struct Config {
    std::string dataset = "multiattr_100k_independent";
    std::string dataset_path;
    std::string query_path;
    std::string attr_path;
    std::string filter_path;
    std::string index_root;
    std::string reordered_data_root;

    int data_size = 100000;
    int query_num = 300;
    int query_k = 10;

    unsigned attr_count = 3;
    unsigned search_ef = 512;
    unsigned eval_queries = 100;

    unsigned insert_count = 100;
    unsigned update_count = 100;
    unsigned delete_count = 100;

    unsigned seed = 2030;
    double rebuild_fraction = 0.05;
    std::string snapshot_dir;
    bool audit_correctness = false;
};

struct FilterCase {
    unsigned query_idx = 0;
    MultiRangeQuery filter;
};

struct EvalResult {
    double recall = 0.0;
    double approximate_ms = 0.0;
    double exact_ms = 0.0;
    double delta_scanned = 0.0;
    double base_candidates = 0.0;
    double base_search_ms = 0.0;
    double delta_scan_ms = 0.0;
    double merge_ms = 0.0;
    std::size_t queries = 0;
    std::size_t audited_results = 0;
    std::size_t stale_version_violations = 0;
    std::size_t deleted_id_violations = 0;
    std::size_t duplicate_id_violations = 0;
    std::size_t predicate_violations = 0;
    std::size_t invalid_id_violations = 0;
    std::size_t inserted_visibility_violations = 0;
    std::size_t updated_visibility_violations = 0;
    std::size_t deleted_visibility_violations = 0;
};

Config parseArgs(int argc, char **argv) {
    Config cfg;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];

        auto value = [&](const char *flag) {
            if (i + 1 >= argc) {
                throw std::runtime_error(
                    std::string("Missing value for ") + flag);
            }
            return argv[++i];
        };

        if (arg == "-dataset")
            cfg.dataset = value("-dataset");
        else if (arg == "-N")
            cfg.data_size = std::stoi(value("-N"));
        else if (arg == "-dataset_path")
            cfg.dataset_path = value("-dataset_path");
        else if (arg == "-query_path")
            cfg.query_path = value("-query_path");
        else if (arg == "-attr_path")
            cfg.attr_path = value("-attr_path");
        else if (arg == "-filter_path")
            cfg.filter_path = value("-filter_path");
        else if (arg == "-index_root")
            cfg.index_root = value("-index_root");
        else if (arg == "-reordered_data_root")
            cfg.reordered_data_root =
                value("-reordered_data_root");
        else if (arg == "-attr_count")
            cfg.attr_count =
                std::stoul(value("-attr_count"));
        else if (arg == "-query_num")
            cfg.query_num =
                std::stoi(value("-query_num"));
        else if (arg == "-query_k")
            cfg.query_k =
                std::stoi(value("-query_k"));
        else if (arg == "-search_ef")
            cfg.search_ef =
                std::stoul(value("-search_ef"));
        else if (arg == "-eval_queries")
            cfg.eval_queries =
                std::stoul(value("-eval_queries"));
        else if (arg == "-insert_count")
            cfg.insert_count =
                std::stoul(value("-insert_count"));
        else if (arg == "-update_count")
            cfg.update_count =
                std::stoul(value("-update_count"));
        else if (arg == "-delete_count")
            cfg.delete_count =
                std::stoul(value("-delete_count"));
        else if (arg == "-seed")
            cfg.seed = std::stoul(value("-seed"));
        else if (arg == "-rebuild_fraction")
            cfg.rebuild_fraction =
                std::stod(value("-rebuild_fraction"));
        else if (arg == "-snapshot_dir")
            cfg.snapshot_dir = value("-snapshot_dir");
        else if (arg == "-audit_correctness")
            cfg.audit_correctness =
                std::stoul(value("-audit_correctness")) != 0;
    }

    if (cfg.dataset_path.empty() ||
        cfg.query_path.empty() ||
        cfg.attr_path.empty() ||
        cfg.filter_path.empty() ||
        cfg.index_root.empty() ||
        cfg.reordered_data_root.empty()) {
        throw std::runtime_error(
            "Required paths are missing");
    }

    return cfg;
}

std::vector<std::string> splitComma(
    const std::string &line) {
    std::vector<std::string> values;
    std::stringstream stream(line);
    std::string value;

    while (std::getline(stream, value, ',')) {
        values.push_back(value);
    }

    return values;
}

std::vector<FilterCase> readFilters(
    const std::string &path,
    unsigned attr_count) {

    std::ifstream input(path);

    if (!input.is_open()) {
        throw std::runtime_error(
            "Cannot open filters: " + path);
    }

    std::vector<FilterCase> result;
    std::string line;
    bool first = true;

    while (std::getline(input, line)) {
        if (line.empty()) {
            continue;
        }

        if (first) {
            first = false;

            if (line.find("query_idx") !=
                std::string::npos) {
                continue;
            }
        }

        const auto columns = splitComma(line);

        if (columns.size() <
            3 + static_cast<std::size_t>(
                    attr_count) * 2) {
            throw std::runtime_error(
                "Malformed filter row");
        }

        FilterCase current;
        current.query_idx =
            std::stoul(columns[0]);

        current.filter.primary_attr =
            std::stoul(columns[2]);

        current.filter.bounds.resize(attr_count);

        std::size_t position = 3;

        for (unsigned attr = 0;
             attr < attr_count;
             ++attr) {
            current.filter.bounds[attr].low =
                std::stof(columns[position++]);

            current.filter.bounds[attr].high =
                std::stof(columns[position++]);
        }

        result.push_back(std::move(current));
    }

    return result;
}

std::vector<unsigned> readRankMapping(
    const std::string &path) {

    std::ifstream input(path, std::ios::binary);

    if (!input.is_open()) {
        throw std::runtime_error(
            "Cannot open mapping: " + path);
    }

    std::uint32_t count = 0;

    input.read(
        reinterpret_cast<char *>(&count),
        sizeof(count));

    std::vector<unsigned> mapping(count);

    input.read(
        reinterpret_cast<char *>(mapping.data()),
        sizeof(unsigned) * mapping.size());

    return mapping;
}

double recallAtK(
    const std::vector<unsigned> &exact,
    const std::vector<unsigned> &actual,
    unsigned k) {

    const std::size_t denominator =
        std::min<std::size_t>(k, exact.size());

    if (denominator == 0) {
        return 1.0;
    }

    std::size_t matches = 0;

    for (std::size_t i = 0;
         i < std::min<std::size_t>(k, actual.size());
         ++i) {
        if (std::find(
                exact.begin(),
                exact.begin() + denominator,
                actual[i]) !=
            exact.begin() + denominator) {
            ++matches;
        }
    }

    return static_cast<double>(matches) /
           static_cast<double>(denominator);
}

std::vector<float> attributesOf(
    const DataWrapper &data,
    unsigned original_id) {

    std::vector<float> result(data.attr_count);

    for (unsigned attr = 0;
         attr < data.attr_count;
         ++attr) {
        result[attr] =
            data.attrs[attr][original_id];
    }

    return result;
}


namespace fs = std::filesystem;

void exportSnapshot(
    const std::string &directory,
    const std::vector<
        dsg::DynamicMultiDsgIndex::SnapshotPoint> &snapshot,
    std::size_t dimension) {

    if (directory.empty()) {
        return;
    }

    if (snapshot.size() >
        std::numeric_limits<std::uint32_t>::max()) {
        throw std::runtime_error(
            "Snapshot contains too many points");
    }

    if (dimension >
        std::numeric_limits<std::uint32_t>::max()) {
        throw std::runtime_error(
            "Snapshot dimension is too large");
    }

    const fs::path root(directory);
    fs::create_directories(root);

    const std::uint32_t count =
        static_cast<std::uint32_t>(snapshot.size());

    const std::uint32_t dim =
        static_cast<std::uint32_t>(dimension);

    // Compact snapshot vectors. Row index is snapshot_local_id.
    {
        std::ofstream output(
            root / "base.snapshot.fbin",
            std::ios::binary | std::ios::trunc);

        if (!output.is_open()) {
            throw std::runtime_error(
                "Cannot write base.snapshot.fbin");
        }

        output.write(
            reinterpret_cast<const char *>(&count),
            sizeof(count));

        output.write(
            reinterpret_cast<const char *>(&dim),
            sizeof(dim));

        for (const auto &point : snapshot) {
            if (point.vector.size() != dimension) {
                throw std::runtime_error(
                    "Snapshot vector dimension mismatch");
            }

            output.write(
                reinterpret_cast<const char *>(
                    point.vector.data()),
                sizeof(float) * dimension);
        }

        if (!output) {
            throw std::runtime_error(
                "Failed while writing snapshot vectors");
        }
    }

    // Attributes use snapshot_local_id as the first column.
    {
        std::ofstream output(
            root / "attrs.snapshot.csv",
            std::ios::trunc);

        if (!output.is_open()) {
            throw std::runtime_error(
                "Cannot write attrs.snapshot.csv");
        }

        output << std::setprecision(
            std::numeric_limits<float>::max_digits10);

        for (std::size_t local_id = 0;
             local_id < snapshot.size();
             ++local_id) {
            output << local_id;

            for (const float value :
                 snapshot[local_id].attrs) {
                output << "," << value;
            }

            output << "\n";
        }
    }

    // snapshot_local_id -> stable original_id.
    {
        std::ofstream output(
            root / "snapshot_to_original.ibin",
            std::ios::binary | std::ios::trunc);

        if (!output.is_open()) {
            throw std::runtime_error(
                "Cannot write snapshot_to_original.ibin");
        }

        output.write(
            reinterpret_cast<const char *>(&count),
            sizeof(count));

        for (const auto &point : snapshot) {
            const std::uint32_t stable_id =
                static_cast<std::uint32_t>(
                    point.original_id);

            output.write(
                reinterpret_cast<const char *>(
                    &stable_id),
                sizeof(stable_id));
        }
    }

    // Human-readable rebuild metadata.
    {
        std::ofstream output(
            root / "snapshot.meta",
            std::ios::trunc);

        if (!output.is_open()) {
            throw std::runtime_error(
                "Cannot write snapshot.meta");
        }

        const std::size_t attr_count =
            snapshot.empty()
                ? 0
                : snapshot.front().attrs.size();

        output
            << "count=" << count << "\n"
            << "dimension=" << dim << "\n"
            << "attribute_count="
            << attr_count << "\n";
    }

    std::cout
        << "snapshot_exported"
        << " directory=" << root.string()
        << " points=" << count
        << " dimension=" << dim
        << "\n";
}

EvalResult evaluate(
    const std::string &phase,
    dsg::DynamicMultiDsgIndex &index,
    const DataWrapper &data,
    const std::vector<FilterCase> &filters,
    unsigned eval_queries,
    unsigned top_k,
    unsigned search_ef,
    bool audit_correctness,
    const std::unordered_set<unsigned> &inserted_ids,
    const std::unordered_set<unsigned> &updated_ids,
    const std::unordered_set<unsigned> &deleted_ids) {

    EvalResult result;
    std::vector<dsg::DynamicMultiDsgIndex::SnapshotPoint>
        committed_snapshot;
    std::unordered_map<
        unsigned,
        const dsg::DynamicMultiDsgIndex::SnapshotPoint *>
        committed_by_id;

    if (audit_correctness) {
        committed_snapshot = index.createSnapshot();
        committed_by_id.reserve(committed_snapshot.size());

        for (const auto &point : committed_snapshot) {
            const auto inserted =
                committed_by_id.emplace(
                    point.original_id, &point);

            if (!inserted.second) {
                ++result.duplicate_id_violations;
            }
        }

        for (const unsigned id : inserted_ids) {
            if (committed_by_id.find(id) ==
                committed_by_id.end()) {
                ++result.inserted_visibility_violations;
            }
        }

        for (const unsigned id : updated_ids) {
            const auto found = committed_by_id.find(id);

            if (found == committed_by_id.end() ||
                found->second->version == 0) {
                ++result.updated_visibility_violations;
            }
        }

        for (const unsigned id : deleted_ids) {
            if (committed_by_id.find(id) !=
                committed_by_id.end()) {
                ++result.deleted_visibility_violations;
            }
        }
    }

    const std::size_t count =
        std::min<std::size_t>(
            eval_queries, filters.size());

    for (std::size_t i = 0; i < count; ++i) {
        const auto &test = filters[i];

        if (test.query_idx >= data.querys.size()) {
            continue;
        }

        const float *query =
            data.querys[test.query_idx];

        const auto exact_start =
            std::chrono::steady_clock::now();

        const auto exact = index.searchExact(
            query, test.filter, top_k);

        const auto exact_end =
            std::chrono::steady_clock::now();

        const auto approximate_start =
            std::chrono::steady_clock::now();

        const auto actual = index.search(
            query,
            test.filter,
            top_k,
            search_ef);

        const auto approximate_end =
            std::chrono::steady_clock::now();

        if (audit_correctness) {
            std::unordered_set<unsigned> query_ids;
            const auto &audit = index.lastResultAudit();

            if (audit.size() != actual.size()) {
                ++result.invalid_id_violations;
            }

            for (std::size_t position = 0;
                 position < actual.size();
                 ++position) {
                const unsigned id = actual[position];
                ++result.audited_results;

                if (!query_ids.insert(id).second) {
                    ++result.duplicate_id_violations;
                }

                const auto found = committed_by_id.find(id);

                if (found == committed_by_id.end()) {
                    if (deleted_ids.find(id) !=
                        deleted_ids.end()) {
                        ++result.deleted_id_violations;
                    } else {
                        ++result.invalid_id_violations;
                    }
                    continue;
                }

                const auto &point = *found->second;

                if (position >= audit.size() ||
                    audit[position].original_id != id ||
                    audit[position].version != point.version) {
                    ++result.stale_version_violations;
                }

                if (point.attrs.size() !=
                    test.filter.bounds.size()) {
                    ++result.predicate_violations;
                    continue;
                }

                for (std::size_t attr = 0;
                     attr < point.attrs.size();
                     ++attr) {
                    const float value = point.attrs[attr];
                    const auto &bound =
                        test.filter.bounds[attr];

                    if (value < bound.low ||
                        value > bound.high) {
                        ++result.predicate_violations;
                        break;
                    }
                }
            }
        }

        result.recall +=
            recallAtK(exact, actual, top_k);

        result.exact_ms +=
            std::chrono::duration<double, std::milli>(
                exact_end - exact_start).count();

        result.approximate_ms +=
            std::chrono::duration<double, std::milli>(
                approximate_end -
                approximate_start).count();

        result.delta_scanned +=
            index.lastStats().delta_scanned;

        result.base_candidates +=
            index.lastStats().base_candidates;

        result.base_search_ms +=
            index.lastStats().base_search_ms;

        result.delta_scan_ms +=
            index.lastStats().delta_scan_ms;

        result.merge_ms +=
            index.lastStats().merge_ms;

        ++result.queries;
    }

    if (result.queries > 0) {
        const double denominator =
            static_cast<double>(result.queries);

        const double average_approximate_ms =
            result.approximate_ms / denominator;

        const double average_base_search_ms =
            result.base_search_ms / denominator;

        const double average_delta_scan_ms =
            result.delta_scan_ms / denominator;

        const double average_merge_ms =
            result.merge_ms / denominator;

        const double other_ms =
            average_approximate_ms -
            average_base_search_ms -
            average_delta_scan_ms -
            average_merge_ms;

        std::cout
            << std::left << std::setw(18) << phase
            << " queries=" << result.queries
            << " recall=" << std::fixed
            << std::setprecision(4)
            << result.recall / denominator
            << " approx_ms="
            << average_approximate_ms
            << " exact_ms="
            << result.exact_ms / denominator
            << " qps="
            << 1000.0 /
                average_approximate_ms
            << " base_search_ms="
            << average_base_search_ms
            << " delta_scan_ms="
            << average_delta_scan_ms
            << " merge_ms="
            << average_merge_ms
            << " other_ms="
            << other_ms
            << " base_candidates="
            << result.base_candidates / denominator
            << " delta_scanned="
            << result.delta_scanned / denominator
            << " delta_size=" << index.deltaSize()
            << " tombstones="
            << index.tombstoneCount()
            << " rebuild="
            << (index.needsRebuild() ? "yes" : "no")
            << "\n";
    }

    if (audit_correctness) {
        std::cout
            << "audit phase=" << phase
            << " audited_results=" << result.audited_results
            << " stale_version_violations="
            << result.stale_version_violations
            << " deleted_id_violations="
            << result.deleted_id_violations
            << " duplicate_id_violations="
            << result.duplicate_id_violations
            << " predicate_violations="
            << result.predicate_violations
            << " invalid_id_violations="
            << result.invalid_id_violations
            << " inserted_visibility_violations="
            << result.inserted_visibility_violations
            << " updated_visibility_violations="
            << result.updated_visibility_violations
            << " deleted_visibility_violations="
            << result.deleted_visibility_violations
            << "\n";
    }

    return result;
}

} // namespace


#include <sys/resource.h>
using namespace std;
using C=chrono::steady_clock;
long ns(C::time_point t){return chrono::duration_cast<chrono::nanoseconds>(C::now()-t).count();}
int batch,reads;string pref; struct State{
 DataWrapper data{10000,10,"s8",1000000};
 vector<unique_ptr<DataWrapper>> rank;
 vector<unique_ptr<hnswlib::L2Space>> spaces;
 vector<unique_ptr<dsg::DynamicSegmentGraph>> graphs;
 unique_ptr<dsg::DynamicMultiDsgIndex> dyn;
 State(int h,int mask){
 ifstream f(h?pref+to_string(mask)+"_"+to_string(h)+".cfg":"bigsift.cfg");int n,d,m;string b,q,a,r,p;f>>n>>d>>m>>b>>q>>a>>r>>p;
 data.readData(b,q);data.readAttributes(a,4);
 vector<dsg::DynamicSegmentGraph*> ptr(4,nullptr);vector<vector<unsigned>> maps(4);
 for(int i=0;i<4;i++)if(mask&(1<<i)){
 auto id=to_string(i);string path=r+"/base.attr"+id+".fbin";
 auto v=make_unique<DataWrapper>(10000,10,"s8",1000000);v->readData(path,q);
 auto space=make_unique<hnswlib::L2Space>(128);auto g=make_unique<dsg::DynamicSegmentGraph>(space.get(),v.get());
 g->load(p+"/attr"+id+".dsg");ptr[i]=g.get();maps[i]=readRankMapping(r+"/rank_to_original.attr"+id+".ibin");
 for(int k=0;k<1000000;k++){auto idx=maps[i].at(k);if(idx>=1000000||memcmp(data.nodes[idx],v->nodes[k],512)!=0)throw runtime_error("mapping");}
 rank.push_back(move(v));spaces.push_back(move(space));graphs.push_back(move(g));}
 dyn=make_unique<dsg::DynamicMultiDsgIndex>(&data,ptr,maps,vector<unsigned>{},batch/1000000.0);
 }};
int main(int argc,char**argv){
 int m=5;batch=atoi(argv[1]);reads=atoi(argv[2]);pref=string("val1/m")+argv[1]+"_"+argv[2]+"_";auto fs=readFilters("data/million03.csv",4);
 auto cur=make_unique<State>(0,m);

 ofstream o("val1/snapshot.csv");set<unsigned> removed;
 for(int id=0;id<50000;id++)cur->dyn->updateAttributes(id,attributesOf(cur->data,id+500000));
 auto query=[&](int h){
 for(int j=0;j<1000;j++){auto& f=fs.at(j);auto t=C::now();
 auto ids=cur->dyn->search(cur->data.querys[f.query_idx],f.filter,10,256);
 auto elapsed=ns(t);o<<h<<','<<j<<','<<elapsed<<',';for(auto y:ids)o<<y<<' ';o<<'\n';
 if(h==1&&j<100&&!ids.empty())removed.insert(ids.front());}o.flush();};
 query(0);auto next=make_unique<State>(1,5);cur.swap(next);next.reset();query(1);
 cur=make_unique<State>(1,5);query(2);ofstream r("val1/removed.txt");
 for(auto id:removed){cur->dyn->erase(id);r<<id<<endl;}query(3);
}
