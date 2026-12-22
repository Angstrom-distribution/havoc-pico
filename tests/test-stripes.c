/* subpixel.c, a copy of picowl's, against stripes.tsv, a copy of its table of
 * what a surface sees for every wl_output.subpixel and wl_output.transform.
 *
 * usage: test-stripes stripes.tsv */
#include <string.h>

#include "check.h"
#include "subpixel.h"

int
main(int argc, char **argv)
{
	FILE *f = argc > 1 ? fopen(argv[1], "r") : NULL;
	char line[256];
	int rows = 0;

	if (!f) {
		fprintf(stderr, "usage: %s stripes.tsv\n", argv[0]);
		return 2;
	}
	CHECK(fgets(line, sizeof(line), f) && !strcmp(line, "version\t1\n"));
	while (fgets(line, sizeof(line), f)) {
		char layout[32], stripes[32], hardware[32];
		int transform, native;

		if (line[0] == '#')
			continue;
		if (sscanf(line, "%31s %d %31s %31s", layout, &transform, stripes,
				   hardware) != 4 ||
			!pw_subpixel_parse(layout, &native)) {
			fprintf(stderr, "bad line: %s", line);
			CHECK(!"bad line");
			continue;
		}
		rows++;
		/* a surface takes unknown as none */
		int got = pw_subpixel_in_client_frame(native, transform);
		const char *name = pw_subpixel_name(
			got == PW_SUBPIXEL_UNKNOWN ? PW_SUBPIXEL_NONE : got);
		if (strcmp(name, stripes))
			fprintf(stderr, "%s %d: %s, wanted %s\n", layout, transform,
					name, stripes);
		CHECK(!strcmp(name, stripes));
		name = pw_subpixel_name(pw_subpixel_advertise(native, transform, 0));
		if (strcmp(name, hardware))
			fprintf(stderr, "%s %d hardware: %s, wanted %s\n", layout,
					transform, name, hardware);
		CHECK(!strcmp(name, hardware));
	}
	fclose(f);
	CHECK(rows == 48);
	CHECK_DONE("stripes");
}
