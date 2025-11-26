# Separate samples as per filter set in FILTER_VALUES

import argparse
import os
import jsonlines
import time
from tqdm import tqdm

FILTER_VALUES = {
    "['meta']['redpajama_set_name']" : ['RedPajamaCommonCrawl', 'RedPajamaC4', 'RedPajamaBook', 'RedPajamaArXiv', 'RedPajamaWikipedia', 'RedPajamaStackExchange']
}

def separate_data(args):
    input_path = args.input_path
    files = os.listdir(input_path)

    w_files = dict()
    for filter_name in FILTER_VALUES:
            for value in FILTER_VALUES[filter_name]:
                w_file_path = os.path.join(args.output_path, value) + '.jsonl'
                w_file = jsonlines.open(w_file_path, 'w')
                w_files[value] = w_file


    for file in tqdm(files):
        with jsonlines.open(os.path.join(input_path, file)) as input_jsonl:
            for obj in input_jsonl:
                for filter_name in FILTER_VALUES:
                    if eval(f"obj{filter_name}") in FILTER_VALUES[filter_name]:
                            value = eval(f"obj{filter_name}")
                            w_files[value].write(obj)

    for w_file in w_files.values() :
        w_file.close()



if __name__ == '__main__':

    s_time = time.time()
    parser = argparse.ArgumentParser()

    parser.add_argument('--input_path', required=True)
    parser.add_argument('--output_path', required=True)

    args = parser.parse_args()

    separate_data(args)
    e_time = time.time()
    print((e_time-s_time)/60, "mins")