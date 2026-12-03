# Karafsa OS - her yeni terminalde K logosu + "I use Karafsa OS btw" sozunu goster
case "$-" in
    *i*)
        if [ -z "$KARAFSA_FASTFETCH_SHOWN" ] && command -v fastfetch >/dev/null 2>&1; then
            export KARAFSA_FASTFETCH_SHOWN=1
            fastfetch
        fi
        ;;
esac
