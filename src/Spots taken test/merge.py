
#grab the number of total unique detections from the output 
with open("resultsIn.txt", "r") as f:
    for line in f:
        if line.startswith("Total unique detections:"):
            in1 = int(line.split(":")[1].strip())
            #extracts the number from the end 
            break

with open("resultsOut.txt", "r") as f:
    for line in f:
        if line.startswith("Total unique detections:"):
            out1 = int(line.split(":")[1].strip())
            break
total = in1 - out1

print(total)
#now write to new file that just contains updated number. This will be considered with current sjsu parking status 

with open('spaces_occupied.txt', 'w') as f:
    f.write("%d"% total)

