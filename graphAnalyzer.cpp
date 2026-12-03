/*
* 
  @author      Mouanes Bouali, VUT FIT Brno, xboualm00
  @brief
  The script works as a manager of the graphGenerator and the hoepmanAlgorithm, it's job is to call for creating the graphs and then analyze their
  time and space complexity.
  It saves the results in txt files.
  it contains the interval variables for the V, density, number of threads and chunks

  format: Public: object creation
                  createTestingGraphs()
                  RunAlgorithmsTestsOnAllGraphs()
          Private:
                  Variables
                  Helper methods:
                  loadGraph()

*/

#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <istream>
#include <string>
#include <thread>
#include <vector>

#include "graph.hpp"
#include "graphGenerator.cpp"
#include "hoepmanAlgortihm.cpp"

class graphAnalyzer {
 public:
  graphAnalyzer() { generator = graphGenerator(); };
 
  
  void createTestingGraphs() {
    // creating the graphs with increasing vertices size only
    for (int i : VerticesInterval) {
      int edgesize = (long long)8 *
                     i;  // density number of vertices, i chose a meduim value
      // generator.createAllGraphs(i, edgesize,8);
    }

    // creatting graphs with increasing edges size only
    for (int d : graphDesnity) {
      int verticesSize = 128000;
      long long edgesize = (long long)d * verticesSize;
      generator.createAllGraphs(verticesSize, edgesize, d);
    }
  }

  void RunAlgorithmsTestsOnAllGraphs() {
    // iterating through the generated graphs and its sub folder to load the graphs
    for (auto& folder :
         std::filesystem::directory_iterator(generator.FOLDERPATH)) {
      if (!folder.is_directory()) {
        continue;
      }
      // creating the naming for the resulted analyzes
      std::string graphType = folder.path().filename().string();
      std::string filepath = "TestResults/" + graphType;
      std::filesystem::create_directories(filepath);
      // we iterate through each generated .txt graph
      for (const auto& file :
           std::filesystem::directory_iterator(folder.path())) {
        if (file.path().extension() != ".txt") continue;
        // load the graph into memory and save it in graph variable
        Graph graph;
        loadGraph(file.path().string(), graph);
        std::string resultPath =
            filepath + "/" + file.path().filename().string();

        if (std::filesystem::exists(resultPath)) { // skip already tested graphs
          continue;
        }

        std::ofstream Resultsfile(resultPath);
        if (!Resultsfile) {
          continue;
        }

        // assigning the graphs to the algorithms and save the results
        Resultsfile << "Graph : Vertices = "
                    << std::to_string(graph.vertices.size())
                    << " and Edges = " << std::to_string(graph.edges.size())
                    << "\n";
        auto hAlgorithm = hoepmanAlgorithm(graph);
        // sequential
        auto sequentialResults = hAlgorithm.StartAnalysingSequentialAlgorithm();
        Resultsfile << "Seqential Results: time: "
                    << std::to_string(sequentialResults.executionTimeMs)
                    << " ms Memory: "
                    << std::to_string(sequentialResults.usedMemoryBytes)
                    << " B\n";

          // parallel
        for (int numberOfThreads = 1; numberOfThreads <= maxThreadsPossible;
             numberOfThreads = numberOfThreads * 2) {
          for (int SizeOfChunks : chunksInterval) {
            auto hParallelAlgorithm = hoepmanAlgorithm(graph);
            auto parallelResults =
                hParallelAlgorithm.StartAnalysingParallelAlgorithm(
                    numberOfThreads, SizeOfChunks);
            Resultsfile << "Parallel Results: time: "
                        << std::to_string(parallelResults.executionTimeMs)
                        << " ms Memory: "
                        << std::to_string(parallelResults.usedMemoryBytes)
                        << " B Number of Thread: "
                        << std::to_string(numberOfThreads)
                        << " Size of chunk: " << std::to_string(SizeOfChunks)
                        << " Rounds: " << std::to_string(parallelResults.rounds)
                        << "\n";
          }
        }
      }
    }
  }

 private:
  graphGenerator generator;
  std::vector<Graph> _testingGraphs;
  std::vector<int> VerticesInterval = {500,    1000,   2000,   4000,
                                       8000,   16000,  32000,  64000,
                                       128000, 256000, 512000, 1024000};
  std::vector<int> chunksInterval = {16, 64, 256, 1024, 4096, 16384};
  std::vector<int> graphDesnity = {2, 4, 8, 16, 32, 64};

  int maxThreadsPossible = std::thread::hardware_concurrency();



  void loadGraph(std::string filePath, Graph& graph) {
    std::ifstream file(filePath);
    if (file) {
      int numberOfVertices = 0;
      int numberOfEdges = 0;
      file >> numberOfVertices;
      for (int u = 0; u < numberOfVertices; u++) {
        graph.vertices.push_back(u);
      }

      Edge e;
      while (file >> e.u >> e.v >> e.weight) {
        graph.edges.push_back(e);
      }
    }
  }
};
int main(int argc, char* argv[]) {
  graphAnalyzer a;

  if (argc > 2) {
    std::cerr << "Usage: graph_analyzer.exe [--analyze|--generate]\n";
    return 2;
  }

  const std::string mode = argc == 2 ? argv[1] : "--analyze";
  if (mode == "--generate") {
    a.createTestingGraphs();
    return 0;
  }
  if (mode != "--analyze") {
    std::cerr << "Usage: graph_analyzer.exe [--analyze|--generate]\n";
    return 2;
  }
  if (!std::filesystem::is_directory("GeneratedGraphs")) {
    std::cerr << "GeneratedGraphs/ does not exist. Run `make generate` first, "
                 "or provide existing graph files.\n";
    return 1;
  }

  a.RunAlgorithmsTestsOnAllGraphs();
  return 0;
}