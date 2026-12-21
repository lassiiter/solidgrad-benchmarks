set -eu
for ((i=0;i<64;i++));do
 if "$1" --exact assembly::tests::standalone_axis_places_local_solid_once_in_mm | grep -q 'test result: ok. 1 passed';then echo pass;else echo fail;fi
done
