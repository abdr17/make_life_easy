# Trims a file to a required number of tokens
# TODO : Add functionality to use multiple threads

import argparse
from tqdm import tqdm
import os

def validate_args(args):
    input, output, tc = args.input, args.output, args.token_count
    if not input.endswith(".txt"):
        assert not output.endswith(".txt"), "If input is a directory, output should also be a directory!"

    else :
        assert os.path.isfile(input), f"Input file {input} does not exist!"
    return

def limit_count_single_file(in_file, out_file, token_count):
    # Open the files
    file_r = open(in_file, "r")
    file_w = open(out_file, 'w')

    # Variable to track the count
    cur_tokens = 0

    # Iterate through the file
    for i, line in tqdm(enumerate(file_r)):
        if cur_tokens < args.token_count:
            # TODO: Need to check whether '\n' should be appended to the line or not
            file_w.write(line)
            cur_tokens += len(line.split(" "))
        else :
            print("\n")
            print("Samples taken :", i)
            print("Tokens taken :", cur_tokens)
            break

    file_r.close
    file_w.close

def limit_count(input, output, token_count):
    if input.endswith(".txt"):
        limit_count_single_file(input, output, token_count)
    else:
        input_files = os.listdir(input)
        print(input_files)
        for file_name in tqdm(input_files):
            if file_name.endswith(".txt"):
                in_file_path = os.path.join(input, file_name)
                out_file_path = os.path.join(output, f"{file_name.rsplit('.', 1)[0]}_out.txt")
                try:
                    limit_count_single_file(in_file_path, out_file_path, token_count)
                except Exception as e:
                    print(f"Exception occured for {in_file_path} : {e}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('-i', '--input', required=True, help="Input file/directory containing .txt files")
    parser.add_argument('-o', '--output', required=True, help="Output file or directory. Provide directory if --input is a directory.")
    parser.add_argument('-tc', '--token_count', type=int, required=True)

    args = parser.parse_args()
    validate_args(args)
    limit_count(args.input, args.output, args.token_count)
