# Trims a file to a required number of tokens

import argparse
from tqdm import tqdm
def limit_count(args):
    file_r = open(args.input_file)
    file_w = open(args.output_file, 'w')
    cur_tokens = 0
    for i, line in tqdm(enumerate(file_r)):
        if cur_tokens < args.token_count:
            file_w.write(line)
            cur_tokens += len(line.split(" "))
        else :
            print("\n")
            print("Samples taken :", i)
            print("Tokens taken :", cur_tokens)
            break

    file_r.close
    file_w.close



if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('-i', '--input_file', required=True)
    parser.add_argument('-o', '--output_file', required=True)
    parser.add_argument('-tc', '--token_count', type=int, required=True)

    args = parser.parse_args()

    limit_count(args)
