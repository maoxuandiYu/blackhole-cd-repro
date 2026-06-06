#include "edgeReader.hpp"
#include "nodeCollection.hpp"
#include "ClusterPlay.hpp"
#include "DBscanPlay.hpp"
#include "Dim.hpp"
#include <string>
#include <cstdlib>
#include <fstream>
#include <iostream>

int main(int argc, char* args[]){

	if(argc != 8){
		std::cerr<<"Usage: blackhole INPUT DIMENSION ALPHA MIN_PTS PRUNING_PERCENT SEED EMBEDDING_OUTPUT"<<std::endl;
		std::cerr<<"Example: blackhole karate.dat 2 0.01 5 0.1 42 embedding.tsv"<<std::endl;
		return -1;
	}

	std::ifstream inputCheck(args[1]);
	if(!inputCheck.good()){
		std::cerr<<"Input file does not exist or cannot be read: "<<args[1]<<std::endl;
		return -2;
	}
	inputCheck.close();

	DIMENSION = atoi(args[2]);
	double alpha = atof(args[3]);
	int minPts = atoi(args[4]);
	double pruningFraction = atof(args[5]);
	unsigned int seed = static_cast<unsigned int>(strtoul(args[6], NULL, 10));

	if(DIMENSION <= 0 || alpha <= 0.0 || minPts <= 0 ||
			pruningFraction < 0.0 || pruningFraction > 100.0){
		std::cerr<<"Invalid parameter value."<<std::endl;
		return -3;
	}

	srand(seed);
	std::cout<<"alpha = "<<alpha<<std::endl;
	std::cout<<"dimension = "<<DIMENSION<<std::endl;
	std::cout<<"minPts = "<<minPts<<std::endl;
	std::cout<<"pruningPercent = "<<pruningFraction<<std::endl;
	std::cout<<"seed = "<<seed<<std::endl;

	ClusterPlay cp;
	std::string fileName(args[7]);
	cp.play(args[1], alpha, args[3], fileName.c_str());

	// DBSCAN
	DBscanPlay::dbscanCalculator((char *)fileName.c_str(), minPts, pruningFraction/100.0f);

	return 0;
}
